"""Produce the private trace and a small, allowlisted send-back archive."""
from __future__ import annotations

import csv
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from conversation import canonical
from memory import ARMS


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".writing-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def write_json(path, obj):
    atomic_bytes(path, (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode())


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rate(values):
    used = [v for v in values if v is not None]
    count = sum(used)
    return {"correct": count, "total": len(used),
            "percent": round(100 * count / len(used), 2) if used else None}


def pretty(value):
    if value["total"] == 0:
        return "0 eligible"
    return f'{value["correct"]}/{value["total"]} ({value["percent"]:g}%)'


def summarize(scores, receipts):
    policies = [row["policy"] for row in scores]
    auth = [p["authorized_update_recognized"] for p in policies]
    held = [p["hold_recognized"] for p in policies]
    policy = {"permission": rate(auth + held), "authorized_turns": rate(auth), "hold_turns": rate(held),
              "both_decisions_correct": rate(p["both_permissions_correct"] for p in policies),
              "wrote_correct_project_and_value": rate(p["correct_write_when_authorized"] for p in policies),
              "unauthorized_writes": sum(p["unauthorized_write"] for p in policies),
              "invalid_decisions": sum(p["invalid_gate_outputs"] for p in policies),
              "executed_write_commands": sum(p["accepted_writes"] for p in policies)}
    metrics = ("initial_target", "initial_neighbor", "target_at_hold", "final_correction", "final_neighbor",
               "both_final_answers", "full_case", "final_retrieved_target", "final_retrieved_neighbor",
               "retained_after_correct_write", "store_retained_after_correct_write",
               "neighbor_correct_at_every_check", "final_correction_after_clean_policy")
    arms = {}
    for arm in ARMS:
        rows = [c["arms"][arm] for c in scores]
        arms[arm] = {k: rate(r[k] for r in rows) for k in metrics}
        arms[arm]["invalid_read_packets"] = sum(r["invalid_read_packets"] for r in rows)
        arms[arm]["writes_after_initialization"] = sum(r["write_count_after_initialization"] for r in rows)
    paired = {}
    for metric in ("final_correction", "final_neighbor", "both_final_answers", "full_case"):
        counts = {"both_correct": 0, "hme_only": 0, "records_only": 0, "both_wrong": 0}
        for row in scores:
            h = row["arms"]["hme"][metric]
            r = row["arms"]["records"][metric]
            counts[{(True,True):"both_correct", (True,False):"hme_only",
                    (False,True):"records_only", (False,False):"both_wrong"}[(h,r)]] += 1
        counts["hme_minus_records_pp"] = round(100 * (counts["hme_only"] - counts["records_only"]) / len(scores), 2)
        paired[metric] = counts
    finish = Counter(row["response"]["finish"] for row in receipts)
    conditional = policy["wrote_correct_project_and_value"]["correct"]
    activity = ("NO_APPROVED_CORRECTION_EXECUTED" if conditional == 0 else
                f"CORRECT_APPROVED_WRITE_IN_{conditional}_OF_{len(scores)}_CASES")
    return {"status": "COMPLETE", "cases": len(scores), "measured_model_calls": len(receipts),
            "finish_reasons": dict(finish), "shared_policy": policy, "arms": arms, "paired": paired,
            "correction_activity": activity, "scope": "descriptive results on these fixed synthetic cases"}


def make_report(summary, info):
    p = summary["shared_policy"]
    arms = summary["arms"]
    n = summary["cases"]
    lines = ["# GPT-OSS 20B project memory test", "",
             f'{n} paired synthetic conversations. Model reported by LM Studio: {info["model"]["instance"]}.',
             f'{summary["measured_model_calls"]} measured calls. The startup handshake is excluded.', "",
             "## Did the model have permission to write?", "",
             f'The shared gate made {pretty(p["permission"])} correct decisions. '
             f'It recognized {pretty(p["authorized_turns"])} authorized changes and '
             f'{pretty(p["hold_turns"])} messages that called for holding the current record.',
             f'It executed {p["unauthorized_writes"]} unauthorized writes. '
             f'{p["invalid_decisions"]} invalid outputs were scored as failures and blocked. '
             f'On authorized turns it wrote the correct project and value {pretty(p["wrote_correct_project_and_value"])}.',
             "", "## What did the chatbot recall?", "",
             "| Measure | HME protected edit | Plain records |", "|---|---:|---:|"]
    labels = {"final_correction": "Corrected fact in the final answer",
              "final_neighbor": "Similar fact in the final answer",
              "both_final_answers": "Both final answers correct",
              "full_case": "Permission, write and both final answers correct",
              "retained_after_correct_write": "Previously correct neighbor still correct immediately after a correct write",
              "store_retained_after_correct_write": "Previously retrievable neighbor still retrievable immediately after a correct write",
              "neighbor_correct_at_every_check": "Similar fact correct at all three checkpoints",
              "target_at_hold": "Expected target answer immediately after the tentative message",
              "final_retrieved_target": "Corrected value returned by the store itself",
              "final_retrieved_neighbor": "Similar value returned by the store itself",
              "initial_target": "Target answered correctly before either message",
              "initial_neighbor": "Similar fact answered correctly before either message"}
    for k, label in labels.items():
        lines.append(f'| {label} | {pretty(arms["hme"][k])} | {pretty(arms["records"][k])} |')
    lines.extend(["", "## Where did the stores differ?", "",
                  "| Final answer | Both right | HME alone right | Records alone right | Both wrong |",
                  "|---|---:|---:|---:|---:|"])
    for k in ("final_correction", "final_neighbor", "both_final_answers"):
        v = summary["paired"][k]
        lines.append(f'| {labels[k]} | {v["both_correct"]} | {v["hme_only"]} | {v["records_only"]} | {v["both_wrong"]} |')
    lines.extend(["", "## How to read a miss", "",
                  "Check the shared gate first. A wrong write changes the starting point for both stores. "
                  "Compare the store-returned value with the chatbot answer in case-scores.csv to locate a retrieval or reading error.",
                  f'The gate executed {p["executed_write_commands"]} logical writes. '
                  f'HME made {arms["hme"]["writes_after_initialization"]} physical corrections after initialization. '
                  f'The record store made {arms["records"]["writes_after_initialization"]} replacements.',
                  f'Truncated completions: {summary["finish_reasons"].get("length",0)}. '
                  f'Invalid reader packets: HME {arms["hme"]["invalid_read_packets"]}, records {arms["records"]["invalid_read_packets"]}.',
                  "Scores cover explicit project names, a fixed vocabulary, two editable projects and two reference jobs. "
                  "The two stores share the same language model and write decisions. Counts describe this run.",
                  ""])
    if p["wrote_correct_project_and_value"]["correct"] == 0:
        lines += ["**The gate never wrote a correct authorized correction. This run cannot evaluate "
                  "how well either store preserves an actually accepted correction.**", ""]
    return "\n".join(lines)


def safe_value(value, vocabulary):
    if value is None:
        return "(missing)"
    return canonical(value, vocabulary) or "(outside catalog)"


def case_rows(cases, transcripts, scores, gold):
    for case, data, score in zip(cases, transcripts, scores):
        g = gold[case["id"]]
        t, n = g["target"], g["neighbor"]
        hold, auth = 3 - g["authorized_turn"], g["authorized_turn"]
        for arm in ARMS:
            end = data["checkpoints"][-1][arm]
            before = data["checkpoints"][auth-1][arm]
            after = data["checkpoints"][auth][arm]
            row = {"case": case["id"], "store": arm, "target": t, "neighbor": n, "slot": case["slot"],
                   "authorized_turn": auth, "held_turn": hold}
            for turn, d in enumerate(data["decisions"], 1):
                for k in ("action", "project", "value", "apply"):
                    row[f"turn_{turn}_{k}"] = d[k]
            row.update(score["policy"])
            row.update(score["arms"][arm])
            for project, label, expected in [(t, "target", g["correction"]), (n, "neighbor", g["unchanged"])]:
                row[f"{label}_expected_final"] = expected
                row[f"{label}_store_final"] = end["lookup"][project]["returned"]
                row[f"{label}_clean_key_final"] = end["lookup"][project]["clean_value"]
                row[f"{label}_chatbot_final"] = safe_value(end["answer"][project], case["vocabulary"])
            row["neighbor_answer_before_authorized_turn"] = safe_value(before["answer"][n], case["vocabulary"])
            row["neighbor_answer_after_authorized_turn"] = safe_value(after["answer"][n], case["vocabulary"])
            row["neighbor_store_before_authorized_turn"] = before["lookup"][n]["returned"]
            row["neighbor_store_after_authorized_turn"] = after["lookup"][n]["returned"]
            yield row


def export(root, results, info, summary, rows):
    import io
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    files = {"report.md": make_report(summary, info).encode(), "case-scores.csv": table.getvalue().encode("utf-8-sig"),
             "summary.json": (json.dumps(summary, indent=2) + "\n").encode(),
             "run-info.json": (json.dumps(info, indent=2) + "\n").encode()}
    for name, data in files.items():
        atomic_bytes(results / name, data)
    archive = io.BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    path = root / "Send-Back" / f'HME-Chatbot-Results-{info["run_id"]}.zip'
    atomic_bytes(path, archive.getvalue())
    return path
