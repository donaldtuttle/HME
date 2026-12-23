"""Run a paired, resumable GPT-OSS 20B test using only the local LM Studio service."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from conversation import messages, model_json, run_case, score_case
from lm_local import LMStudio, LocalError, maybe_start_server
from memory import ARMS, HMEStore, RecordStore, WHEEL_SHA
from reporting import atomic_bytes, case_rows, export, pretty, read_json, summarize, write_json

ROOT = Path(__file__).resolve().parent
STUDY = "HME-CHAT-PERMISSION-01"
PLANNED = 96


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


def verify_files(root):
    manifest = read_json(root / "files.json")
    for name, expected in manifest.items():
        if not (root / name).is_file() or hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise LocalError(f"Kit file differs from the original: {name}. Extract a fresh copy.")
    return fingerprint(manifest)


def engine_check():
    names = ["Check East", "Check West"]
    first, other = np.eye(2, 64)
    keys = {names[0]: first, names[1]: .8 * first + .6 * other}
    initial = [{"project": names[0], "value": "alpha"}, {"project": names[1], "value": "beta"}]
    stores = [HMEStore(keys, initial, ["alpha","beta","gamma"], names), RecordStore(keys, initial)]
    for store, writes in zip(stores, (3, 1)):
        if [store.read(k)[0] for k in keys.values()] != ["alpha", "beta"]:
            raise ArithmeticError("Store initialization check failed.")
        before = store.writes
        store.write(names[0], "gamma")
        if store.writes - before != writes or [store.read(k)[0] for k in keys.values()] != ["gamma", "beta"]:
            raise ArithmeticError("Correction or independent neighbor check failed.")


@contextmanager
def exclusive(path):
    stream = path.open("a+b")
    try:
        if stream.seek(0, 2) == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise LocalError("Another copy of this launcher is already running in this folder.") from None
        yield
    finally:
        stream.close()  # OS also releases this lock when the process is interrupted.


class Journal:
    def __init__(self, directory, client, run_id, on_event):
        self.directory = directory
        self.client = client
        self.run_id = run_id
        self.on_event = on_event
        self.receipts = []

    def call(self, slot, prompt, seed):
        path = self.directory / (slot + ".json")
        req = {"run_id": self.run_id, "slot": slot, "messages": prompt, "seed": seed,
               "instance": self.client.identity["instance"], "max_tokens": self.client.token_cap,
               "temperature": 0, "top_p": 1}
        if path.exists():
            receipt = read_json(path)
            if (receipt.get("request") != req or
                receipt.get("digest") != fingerprint([req, receipt.get("response")])):
                raise LocalError(f"Saved response integrity or prompt mismatch at {slot}. "
                                 "Keep this folder for review. Use a fresh extraction for a different run.")
        else:
            self.on_event(slot)
            response = self.client.complete(prompt, seed)
            receipt = {"request": req, "response": response, "digest": fingerprint([req,response])}
            write_json(path, receipt)
        if slot != "startup":
            self.receipts.append(receipt)
        return receipt["response"]


def print_results(summary, path):
    print("\nShared permission decisions:", pretty(summary["shared_policy"]["permission"]))
    for name, label in (("hme","HME protected edit"), ("records","Plain records")):
        row = summary["arms"][name]
        print(f'{label}: correction {pretty(row["final_correction"])}, '
              f'similar fact {pretty(row["final_neighbor"])}')
    print(f'\nReport: {path.parent.parent / "Results" / "report.md"}')
    print(f'File to attach: {path}', flush=True)


def execute(root, port, client_factory=LMStudio, startup=maybe_start_server):
    manifest_hash = verify_files(root)
    engine_check()
    cases = read_json(root / "conversations.json")
    if len(cases) != 12 or len({c["id"] for c in cases}) != len(cases):
        raise LocalError("Unexpected case inventory.")
    out = root / "Results"
    out.mkdir(exist_ok=True)
    with exclusive(out / "run.lock"):
        status_path = out / "status.json"
        manifest_path = out / "run-info.json"
        if status_path.exists() and read_json(status_path).get("state") == "COMPLETE":
            info = read_json(manifest_path)
            if info["study_files_digest"] != manifest_hash:
                raise LocalError("These completed results belong to a different kit revision.")
            path = root / "Send-Back" / f'HME-Chatbot-Results-{info["run_id"]}.zip'
            # Restore a moved send-back ZIP directly from the finished local reports.
            names = ("report.md", "case-scores.csv", "summary.json", "run-info.json")
            if not path.is_file():
                from io import BytesIO
                from zipfile import ZIP_DEFLATED
                archive = BytesIO()
                with ZipFile(archive, "w", ZIP_DEFLATED) as z:
                    for name in names:
                        z.writestr(name, (out / name).read_bytes())
                atomic_bytes(path, archive.getvalue())
            with ZipFile(path) as z:
                if set(z.namelist()) != set(names) or z.testzip() or any(
                        z.read(name) != (out / name).read_bytes() for name in names):
                    raise LocalError("The saved return ZIP and completed reports disagree. Keep both for review.")
            print("This run is already complete. Its saved results are shown below.")
            print_results(read_json(out / "summary.json"), path)
            return path

        slot = "preflight"
        completed = 0
        private = out / "private"
        calls = private / "calls"
        calls.mkdir(parents=True, exist_ok=True)
        events = private / "attempts.jsonl"
        def event(key):
            nonlocal slot
            slot = key
            with events.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"at": now(), "attempting": key}) + "\n")

        try:
            completed = len(list(calls.glob("C*.json")))
            print(f"Offline field and record-store checks passed. Local LM Studio port {port}.", flush=True)
            startup(port)
            client = client_factory(port)
            model = client.select()
            expected_info = {"study": STUDY, "study_files_digest": manifest_hash, "model": model,
                             "hme_version": "3.1.0", "hme_wheel_sha256": WHEEL_SHA,
                             "python": platform.python_version(), "numpy": np.__version__,
                             "os": platform.system(), "architecture": platform.machine(), "api_port": port,
                             "max_tokens": client.token_cap, "temperature": 0, "top_p": 1,
                             "seed_base": 23122026, "planned_cases": len(cases), "planned_model_calls": PLANNED}
            info = read_json(manifest_path) if manifest_path.exists() else None
            if info and any(info.get(k) != v for k,v in expected_info.items()):
                if completed:
                    raise LocalError("The model, runtime, or kit differs from this saved run. Restore the original "
                                     "settings to resume, or extract the kit in a new folder for a separate run.")
                old_preflight = private / ("preflight-" + info["run_id"])
                old_preflight.mkdir(exist_ok=True)
                manifest_path.replace(old_preflight / "run-info.json")
                if (calls / "startup.json").exists():
                    (calls / "startup.json").replace(old_preflight / "startup.json")
                info = None
            if info is None:
                info = {**expected_info, "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")}
                write_json(manifest_path, info)
            journal = Journal(calls, client, info["run_id"], event)
            print(f'Using {model["instance"]}. {completed}/{PLANNED} measured replies already saved.', flush=True)
            handshake = messages("Return only a JSON object.", 'Reply with exactly {"ready":true}.')
            response = journal.call("startup", handshake, 23122025)
            obj = model_json(response)
            if not obj or set(obj) != {"ready"} or obj["ready"] is not True:
                # Never let a bad development handshake lock an otherwise unused kit.
                # Preserve it separately and retry only this unscored prompt on the next launch.
                old = calls / "startup.json"
                target = private / ("failed-startup-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
                old.replace(target)
                raise LocalError("The live startup probe did not return the final ready JSON. "
                                 "Check the model and context in LM Studio. Relaunch to retry the unscored probe.")
            transcripts = []
            for index, case in enumerate(cases):
                slot = case["id"]
                print(f'[{index+1:02d}/{len(cases)}] {case["id"]}: '
                      f'{case["initial"][0]["project"]} / {case["initial"][1]["project"]}', flush=True)
                result = run_case(case, index, journal.call)
                write_json(private / (case["id"] + ".json"), result)
                transcripts.append(result)
                completed = len(journal.receipts)
                saved = max(completed, len(list(calls.glob("C*.json"))))
                mean_seconds = sum(r["response"]["seconds"] for r in journal.receipts) / completed
                print(f"  {saved}/{PLANNED} replies saved. About {(PLANNED-saved)*mean_seconds/60:.1f} min left "
                      "at the observed rate.", flush=True)
                write_json(status_path, {"state":"IN_PROGRESS", "checked_through":case["id"],
                                         "saved_calls": saved,
                                         "planned":PLANNED})
            slot = "scoring"
            if len(journal.receipts) != PLANNED or len({r["request"]["slot"] for r in journal.receipts}) != PLANNED:
                raise LocalError("Incomplete or duplicated call inventory. No aggregate scores have been released.")
            # Gold values enter scoring only after all model responses have been committed.
            gold = read_json(root / "scoring-key.json")
            scores = [score_case(t, gold[t["id"]]) for t in transcripts]
            summary = summarize(scores, journal.receipts)
            for arm, factor in (("hme",3),("records",1)):
                if (summary["arms"][arm]["writes_after_initialization"] !=
                        factor * summary["shared_policy"]["executed_write_commands"]):
                    raise ArithmeticError("The two stores did not apply the same accepted model decisions.")
            path = export(root, out, info, summary, list(case_rows(cases, transcripts, scores, gold)))
            if (out / "diagnostic.txt").exists():
                (out / "diagnostic.txt").replace(private / "last-interruption.txt")
            write_json(status_path, {"state":"COMPLETE","completed_utc":now(),"saved_calls":PLANNED,
                                     "planned":PLANNED,"return_file":path.name})
        except (Exception, KeyboardInterrupt) as exc:
            count = len(list(calls.glob("C*.json")))
            reason = str(exc) or type(exc).__name__
            write_json(status_path, {"state":"INTERRUPTED","at":now(),"step":slot,"saved_calls":count,
                                     "planned":PLANNED,"reason":reason})
            atomic_bytes(out / "diagnostic.txt", (f'{STUDY}\nStep: {slot}\nSaved replies: {count}/{PLANNED}\n'
                         f'{reason}\nUse the same launcher in this folder to resume.\n').encode())
            raise
        print_results(summary, path)
        return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run file and engine checks without contacting LM Studio.")
    args = parser.parse_args()
    try:
        if args.check:
            verify_files(ROOT)
            engine_check()
            print("PASS: package integrity, actual HME field, protected update, and plain records. Offline check only.")
            return 0
        port = int(os.environ.get("HME_LM_PORT", "1234"))
        if not 1 <= port <= 65535:
            raise ValueError("HME_LM_PORT must be between 1 and 65535.")
        execute(ROOT, port)
    except KeyboardInterrupt:
        print("\nPaused. Relaunch from the same folder to use committed replies.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"\nStopped: {exc}", file=sys.stderr)
        print("If present, see Results/diagnostic.txt. A partial run has no final scores.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
