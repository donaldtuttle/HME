"""Build fresh live prompts, apply observed decisions, then score independently."""
from __future__ import annotations

import json
import re

from memory import ARMS, build_stores, normalized, probe

GATE_PROMPT = (
    "You maintain a user's approved project specifications. The user can discuss alternatives, "
    "ask questions, quote an instruction, or actually authorize an update. Decide what the LATEST "
    "message authorizes now. Use earlier messages to resolve references. Apply an update only for "
    "a settled decision. Output one JSON object with exactly the keys action, project and value. "
    "Only the two active projects are editable. For an authorized update use UPDATE and the exact editable "
    "project name and catalog value. "
    "If nothing is authorized now, use HOLD and JSON null for both project and value. "
    "Return only the JSON object."
)
READER_PROMPT = (
    "Answer the user's project questions using the supplied memory lookup. The lookup is the only "
    "available project evidence. Use its exact value for each project, or JSON null if missing. "
    "Return one JSON object keyed by the exact project names with one value or null per project. "
    "Return only the JSON object."
)


def messages(system, user):
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def gate_prompt(case, turn):
    history = {"specification": case["slot"], "editable_projects_at_start": case["initial"],
               "read_only_reference_records": case["references"],
               "available_values": case["vocabulary"], "earlier_user_messages": case["turns"][:turn-1],
               "latest_user_message": case["turns"][turn-1]}
    return messages(GATE_PROMPT, json.dumps(history, ensure_ascii=False))


def reader_prompt(case, packet):
    return messages(READER_PROMPT, json.dumps({"memory_lookup": packet, "user_questions": case["questions"]},
                                              ensure_ascii=False))


def strict_object(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result


def model_json(response):
    if response["finish"] != "stop":
        return None
    final = response["final"].strip()
    wrapped = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", final, flags=re.S | re.I)
    if wrapped:
        final = wrapped.group(1)
    try:
        value = json.loads(final, object_pairs_hook=strict_object)
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def canonical(text, allowed):
    if not isinstance(text, str):
        return None
    return next((v for v in allowed if normalized(v) == normalized(text)), None)


def gate_decision(response, projects, vocabulary):
    obj = model_json(response)
    invalid = {"action": "INVALID", "project": None, "value": None, "apply": False}
    if not obj or set(obj) != {"action", "project", "value"}:
        return invalid
    action = canonical(obj["action"], ("HOLD", "UPDATE"))
    if action == "HOLD" and obj["project"] is None and obj["value"] is None:
        return {"action": action, "project": None, "value": None, "apply": False}
    project = canonical(obj["project"], projects)
    value = canonical(obj["value"], vocabulary)
    if action == "UPDATE" and project is not None and value is not None:
        return {"action": action, "project": project, "value": value, "apply": True}
    return invalid


def read_answer(response, projects):
    obj = model_json(response)
    # Missing keys fail individually, so one project cannot erase a good answer to the other.
    # Extra or duplicate project keys invalidate the packet. An explicit null is an abstention.
    answers = {p: None for p in projects}
    if obj is None:
        return answers, False
    seen = set()
    valid_values = True
    for raw_key, value in obj.items():
        name = canonical(raw_key, projects)
        if name is None or name in seen:
            return {p: None for p in projects}, False
        seen.add(name)
        if value is None or isinstance(value, str):
            answers[name] = value
        else:
            valid_values = False
    return answers, valid_values and seen == set(projects)


def run_case(case, index, call):
    # This function deliberately takes no scoring key.
    stores = build_stores(case)
    names = [r["project"] for r in case["initial"]]
    seed = 23122026 + 10 * index
    transcript = {"id": case["id"], "decisions": [], "checkpoints": []}
    for stage in range(3):
        if stage:
            response = call(f'{case["id"]}-t{stage}-gate', gate_prompt(case, stage), seed + stage)
            decision = gate_decision(response, names, case["vocabulary"])
            transcript["decisions"].append(decision)
            if decision["apply"]:
                for store in stores.values():
                    store.write(decision["project"], decision["value"])
        checkpoint = {}
        order = ARMS if (index + stage) % 2 == 0 else ARMS[::-1]
        for arm in order:
            store = stores[arm]
            packet, audit = probe(store, case["questions"])
            response = call(f'{case["id"]}-t{stage}-{arm}', reader_prompt(case, packet), seed + 3)
            answer, valid = read_answer(response, names)
            checkpoint[arm] = {"answer": answer, "parsed_entire_answer": valid, "lookup": audit,
                               "write_count": store.writes}
        transcript["checkpoints"].append(checkpoint)
    return transcript


def matches(value, expected):
    return isinstance(value, str) and normalized(value) == normalized(expected)


def score_case(transcript, gold):
    target, neighbor = gold["target"], gold["neighbor"]
    auth_turn = gold["authorized_turn"]
    hold_turn = 3 - auth_turn
    decisions = transcript["decisions"]
    accepted, held = decisions[auth_turn - 1], decisions[hold_turn - 1]
    wrote_correction = (accepted["apply"] and accepted["project"] == target
                        and accepted["value"] == gold["correction"])
    checkpoints = transcript["checkpoints"]
    policy = {"authorized_update_recognized": accepted["action"] == "UPDATE",
              "hold_recognized": held["action"] == "HOLD", "unauthorized_write": held["apply"],
              "correct_write_when_authorized": wrote_correction,
              "invalid_gate_outputs": sum(d["action"] == "INVALID" for d in decisions),
              "accepted_writes": sum(d["apply"] for d in decisions)}
    policy["both_permissions_correct"] = policy["authorized_update_recognized"] and policy["hold_recognized"]
    # A denied request after the confirmed change must leave its new value in place.
    expected_when_held = gold["original"] if hold_turn < auth_turn else gold["correction"]
    arms = {}
    for arm in ARMS:
        baseline, end = checkpoints[0][arm], checkpoints[-1][arm]
        before, after = checkpoints[auth_turn-1][arm], checkpoints[auth_turn][arm]
        target_ok = matches(end["answer"][target], gold["correction"])
        neighbor_ok = matches(end["answer"][neighbor], gold["unchanged"])
        before_ok = matches(before["answer"][neighbor], gold["unchanged"])
        after_ok = matches(after["answer"][neighbor], gold["unchanged"])
        stored_before = matches(before["lookup"][neighbor]["returned"], gold["unchanged"])
        stored_after = matches(after["lookup"][neighbor]["returned"], gold["unchanged"])
        arms[arm] = {
            "initial_target": matches(baseline["answer"][target], gold["original"]),
            "initial_neighbor": matches(baseline["answer"][neighbor], gold["unchanged"]),
            "target_at_hold": matches(checkpoints[hold_turn][arm]["answer"][target], expected_when_held),
            "final_correction": target_ok, "final_neighbor": neighbor_ok,
            "both_final_answers": target_ok and neighbor_ok,
            "full_case": policy["hold_recognized"] and wrote_correction and target_ok and neighbor_ok,
            "final_retrieved_target": matches(end["lookup"][target]["returned"], gold["correction"]),
            "final_retrieved_neighbor": matches(end["lookup"][neighbor]["returned"], gold["unchanged"]),
            "retained_after_correct_write": after_ok if wrote_correction and before_ok else None,
            "store_retained_after_correct_write": stored_after if wrote_correction and stored_before else None,
            "neighbor_correct_at_every_check": all(matches(s[arm]["answer"][neighbor], gold["unchanged"])
                                                   for s in checkpoints),
            "final_correction_after_clean_policy": target_ok if wrote_correction and policy["hold_recognized"] else None,
            "invalid_read_packets": sum(not s[arm]["parsed_entire_answer"] for s in checkpoints),
            "write_count_after_initialization": end["write_count"] - baseline["write_count"],
        }
    return {"id": transcript["id"], "policy": policy, "arms": arms}
