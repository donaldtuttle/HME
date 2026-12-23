"""Use only a loopback LM Studio server; retain only explicit final-answer content."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

EXPECTED = ("openai/gpt-oss-20b", "gpt-oss-20b")
HOST = "127.0.0.1"


class LocalError(RuntimeError):
    pass


class HTTPError(LocalError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def maybe_start_server(port):
    try:
        with socket.create_connection((HOST, port), timeout=2):
            return
    except OSError:
        pass
    hint = f"Open LM Studio, load openai/gpt-oss-20b, and start the local server on port {port}."
    if os.name == "nt":
        cli = shutil.which("lms.exe") or Path.home() / ".lmstudio" / "bin" / "lms.exe"
        if Path(cli).is_file():
            print("Starting the LM Studio server on loopback...", flush=True)
            try:
                subprocess.run([str(cli), "server", "start", "--bind", HOST, "--port", str(port)],
                               timeout=90, check=False, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                pass
            for _ in range(12):
                try:
                    with socket.create_connection((HOST, port), timeout=1):
                        return
                except OSError:
                    time.sleep(0.5)
    raise LocalError("Could not reach LM Studio. " + hint)


def final_text(message):
    text = message.get("content")
    if isinstance(text, list):
        text = "".join(p.get("text", "") for p in text if isinstance(p, dict)
                       and p.get("type") in ("text", "output_text") and isinstance(p.get("text"), str))
    if not isinstance(text, str):
        return ""
    # Some runtimes put reasoning inside content. Never persist those blocks.
    if "<think>" in text or "</think>" in text:
        if "</think>" not in text:
            return ""
        text = text.rsplit("</think>", 1)[1]
    if "<|channel|>" in text:
        final = "<|channel|>final<|message|>"
        if final not in text:
            return ""
        text = text.rsplit(final, 1)[1].split("<|end|>")[0].split("<|return|>")[0]
    return text.strip()


class LMStudio:
    def __init__(self, port=1234):
        self.port = port
        self.token = os.environ.get("LM_API_TOKEN") or os.environ.get("LM_STUDIO_API_TOKEN")
        self.identity = None

    def request(self, path, data=None, timeout=300):
        connection = http.client.HTTPConnection(HOST, self.port, timeout=timeout)
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        try:
            connection.request("GET" if data is None else "POST", path,
                               None if data is None else json.dumps(data), headers)
            response = connection.getresponse()
            body = response.read(2_000_001)
            status = response.status
        except (OSError, http.client.HTTPException) as exc:
            raise LocalError(f"Local connection failed at {path} ({type(exc).__name__}). "
                             "Check that LM Studio is running on the selected port, then relaunch.") from None
        finally:
            connection.close()
        if status >= 300:
            tip = "Check the local LM Studio server log and model status."
            if status in (401, 403):
                tip = "Use your local LM Studio token in the LM_API_TOKEN environment variable, then relaunch."
            elif status == 404:
                tip = "Check the model identifier and the server's API support."
            elif status == 400:
                tip = "Check the loaded model and its context length in LM Studio."
            elif status >= 500 and b"peg-native" in body.lower():
                tip = "The runtime reported peg-native format. Reload GPT-OSS with a compatible runtime in LM Studio."
            raise HTTPError(status, f"LM Studio returned HTTP {status} at {path}. {tip}")
        if len(body) > 2_000_000:
            raise LocalError(f"Oversized local response at {path}.")
        try:
            result = json.loads(body)
        except (ValueError, UnicodeError):
            raise LocalError(f"LM Studio did not return JSON at {path}.") from None
        if not isinstance(result, dict):
            raise LocalError(f"Unexpected local response at {path}.")
        return result

    def select(self):
        # Prefer actual loaded instance metadata. Older builds may only expose /v1/models.
        try:
            native = self.request("/api/v1/models", timeout=15)
        except HTTPError as exc:
            if exc.status not in (404, 405):
                raise
            native = {}
        if isinstance(native.get("models"), list):
            candidates = [m for m in native["models"] if m.get("type") == "llm" and m.get("key") in EXPECTED]
            if not candidates:
                raise LocalError("The local model catalog does not contain openai/gpt-oss-20b. "
                                 "Select that model in LM Studio, then relaunch.")
            model = next((m for m in candidates if m.get("loaded_instances")), candidates[0])
            instances = model.get("loaded_instances") or []
            if not instances:
                print("Loading the already-installed GPT-OSS 20B...", flush=True)
                self.request("/api/v1/models/load", {"model": model["key"]}, timeout=360)
                inventory = self.request("/api/v1/models", timeout=15).get("models", [])
                model = next((m for m in inventory if m.get("key") == model["key"]), {})
                instances = model.get("loaded_instances") or []
            exact = [i for i in instances if i.get("id") == model.get("key")]
            if len(instances) == 1:
                instance = instances[0]
            elif len(exact) == 1:
                instance = exact[0]
            else:
                raise LocalError("Could not identify one loaded GPT-OSS 20B instance. "
                                 "Load a single instance of openai/gpt-oss-20b and relaunch.")
            if not isinstance(instance.get("id"), str) or not instance["id"]:
                raise LocalError("The loaded GPT-OSS instance has no model ID.")
            cfg = instance.get("config") or {}
            self.identity = {"key": model["key"], "instance": instance["id"],
                             "quantization": model.get("quantization"), "variant": model.get("selected_variant"),
                             "config": cfg, "catalog": "native"}
        else:
            compat = self.request("/v1/models", timeout=15)
            ids = {m.get("id") for m in compat.get("data", [])}
            name = next((n for n in EXPECTED if n in ids), None)
            if not name:
                raise LocalError("The compatibility API does not list openai/gpt-oss-20b. "
                                 "Load it in LM Studio, then relaunch.")
            self.identity = {"key": name, "instance": name, "quantization": None,
                             "variant": None, "config": {}, "catalog": "compatibility"}
        context = self.identity["config"].get("context_length")
        self.token_cap = min(4096, context - 768) if isinstance(context, int) and context > 0 else 2048
        if self.token_cap < 512:
            raise LocalError("The selected context is too small. Reload the model with at least 2048 context tokens.")
        return self.identity

    def complete(self, messages, seed):
        request = {"model": self.identity["instance"], "messages": messages, "temperature": 0,
                   "top_p": 1, "seed": seed, "max_tokens": self.token_cap, "stream": False}
        start = time.monotonic()
        reply = self.request("/v1/chat/completions", request)
        if reply.get("model") not in {self.identity["key"], self.identity["instance"]}:
            raise LocalError("The completion reported a different or missing model ID. "
                             "Check the loaded GPT-OSS instance before resuming.")
        choices = reply.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise LocalError("The local endpoint did not return one chat choice.")
        choice = choices[0]
        if not isinstance(choice.get("message"), dict):
            raise LocalError("The local chat choice has no assistant message.")
        finish = choice.get("finish_reason")
        if finish not in ("stop", "length"):
            raise LocalError("Unexpected completion finish reason. Check the local server runtime.")
        # Deliberately discard reasoning fields and any backend-specific response metadata.
        usage = reply.get("usage") or {}
        return {"model": reply["model"], "finish": finish, "final": final_text(choice["message"]),
                "seconds": round(time.monotonic()-start, 3),
                "usage": {k: usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")
                          if isinstance(usage.get(k), int)}}
