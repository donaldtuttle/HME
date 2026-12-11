"""Compare HME and cosine nearest neighbor on held-out three-note keyboard cues."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

# A direct checkout run and the flat study download both use their own engine.
if __name__ == "__main__" and not Path(__file__).with_name("hme_engine.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import hme_engine

ENGINE_SHA256 = "080a20056c6c5c88e49c6307845277002ad2091a6a1d7dec66961317bc2c0167"
POSITION = (20, 22)
GAPS = {"A": (0.33, 0.46), "B": (0.46, 0.33)}
ACCENTS = {"A": (84, 72, 78), "B": (78, 72, 84)}
ENDINGS = {"A": 79, "B": 57}
SESSIONS = 24
TEST_PER_PHRASE = 20
# Number of distinct stored records per phrase. Copy arms repeat the first take.
PRACTICE = {
    "one_each": (1, 1),
    "copy_eight_each": (8, 8),
    "eight_varied_each": (8, 8),
    "one_A_eight_B_copies": (1, 8),
    "one_A_eight_B_varied": (1, 8),
}
BALANCED_VARIED = "eight_varied_each"
TRIAL_FIELDS = ("session", "cue", "condition", "target", "hme", "nn", "erased")
SESSION_FIELDS = ("session", "condition", "method", "high_correct_of_20",
                  "low_correct_of_20", "overall_correct_of_40")


def make_take(label, rng):
    """Generate four note events as [MIDI pitch, onset, duration, velocity]."""
    tempo = np.exp(rng.normal(0, 0.10))
    skew = rng.normal(0, 0.047)
    gaps = np.clip(tempo * np.array(GAPS[label]) + [skew, -skew] + rng.normal(0, 0.018, 2),
                   0.14, 0.85)
    onsets = [0.0, round(float(gaps[0]), 4), round(float(gaps.sum()), 4)]
    last_gap = round(float(np.clip(0.42 * tempo + rng.normal(0, 0.018), 0.25, 0.7)), 4)
    touch = np.asarray(ACCENTS[label]) + rng.normal(0, 7) + rng.normal(0, 6, 3)
    velocities = np.clip(touch.round(), 35, 118).astype(int).tolist()
    gate = np.clip(rng.normal(0.70, 0.08) + rng.normal(0, 0.07, 3), 0.35, 0.98)
    # The third duration uses a fixed beat length to keep the fourth onset hidden.
    durations = np.round(gate * np.array([gaps[0], gaps[1], 0.38]), 4)
    notes = [[pitch, onset, float(duration), velocity] for pitch, onset, duration, velocity
             in zip((60, 64, 62), onsets, durations, velocities)]
    notes.append([ENDINGS[label], round(onsets[-1] + last_gap, 4), 0.40, 81])
    return notes


def encode_prefix(notes):
    """Read only the first three notes, even when passed the complete take."""
    _, onsets, durations, velocities = np.asarray(notes[:3], dtype=float).T
    gaps = np.diff(onsets)
    centers = np.linspace(0.15, 0.71, 5)
    timing = np.exp(-0.5 * ((gaps[:, None] - centers) / 0.09) ** 2)
    return np.r_[timing.flatten(), durations / np.r_[gaps, 0.38], velocities / 127.0]


def make_session(session):
    practice_rng, cue_rng = (np.random.default_rng(np.random.SeedSequence([20261211, session, stream]))
                             for stream in (1, 2))
    bank = {label: [make_take(label, practice_rng) for _ in range(8)] for label in GAPS}
    cues = [(label, make_take(label, cue_rng)) for _ in range(TEST_PER_PHRASE) for label in GAPS]
    return bank, cues


def practice_slots(condition):
    """Interleave high and low records in the write order used for the study."""
    sizes = PRACTICE[condition]
    return [(label, i if "varied" in condition else 0)
            for i in range(max(sizes)) for label, n in zip(GAPS, sizes) if i < n]


def winning_index(scores, labels):
    """Return the best record, or abstain if different phrases tie for first."""
    best = int(np.argmax(scores))
    tied = np.isclose(scores, scores[best], rtol=0.0, atol=1e-12)
    if any(label != labels[best] for label, near_best in zip(labels, tied) if near_best):
        return None
    return best


def run_arm(condition, bank, cues, with_audio=False):
    slots = practice_slots(condition)
    labels = [label for label, _ in slots]
    stored = [bank[label][i] for label, i in slots]
    features = np.stack([encode_prefix(take) for take in stored])
    unit_features = features / np.linalg.norm(features, axis=1, keepdims=True)
    engine = hme_engine.HMEEngine(memory_size=64, encoding_resolution=16)
    record_index = {}
    for i, vector in enumerate(features):
        record = engine.encode_memory(vector, position=POSITION, tag=f"event-{i:02}")
        record_index[record.artifact_id] = i
    if len(record_index) != len(slots):
        raise RuntimeError("A practice write lost a record")

    def hme_winner(query):
        hits = engine.retrieve_memory(POSITION, query=query, top_k=len(slots)).hits
        if len(hits) != len(slots):
            raise RuntimeError("HME did not score every practice record")
        scores = np.empty(len(slots))
        for hit in hits:
            scores[record_index[hit.artifact_id]] = hit.final_score
        return winning_index(scores, labels)

    results = []
    for target, notes in cues:
        query = encode_prefix(notes)
        hme = hme_winner(query)
        neighbor = winning_index(unit_features @ (query / np.linalg.norm(query)), labels)
        result = {"target": target, "hme": None if hme is None else labels[hme],
                  "nn": None if neighbor is None else labels[neighbor]}
        if with_audio and hme is not None and neighbor is not None:
            result["audio"] = {
                "target": target, "cue": notes[:3], "reference": notes,
                "hme": {"label": labels[hme], "notes": stored[hme]},
                "nn": {"label": labels[neighbor], "notes": stored[neighbor]},
            }
        results.append(result)
    if condition == BALANCED_VARIED:
        engine.hme.clear(keep_records=True)
        for result, (_, notes) in zip(results, cues):
            winner = hme_winner(encode_prefix(notes))
            result["erased"] = None if winner is None else labels[winner]
    return results


def summarize(rows):
    counts = {}
    session_rows = []
    for condition in PRACTICE:
        methods = ("hme", "nn", "erased") if condition == BALANCED_VARIED else ("hme", "nn")
        subset = [row for row in rows if row["condition"] == condition]
        by_session = {}
        for row in subset:
            by_session.setdefault(row["session"], []).append(row)
        totals = {}
        ties = {}
        for method in methods:
            totals[method] = {label: 0 for label in GAPS}
            ties[method] = sum(row[method] is None for row in subset)
            for session, trials in by_session.items():
                correct = {label: sum(row["target"] == row[method] == label for row in trials)
                           for label in GAPS}
                for label in GAPS:
                    totals[method][label] += correct[label]
                session_rows.append((session, condition, method, correct["A"], correct["B"],
                                     correct["A"] + correct["B"]))
        counts[condition] = {**totals, "ties": ties}
    return counts, session_rows


def paired_changes(session_rows):
    """Reproduce the report's intervals by resampling whole paired sessions."""
    groups = {}
    for session, condition, method, _, _, correct in session_rows:
        groups.setdefault((condition, method), {})[session] = correct / (2 * TEST_PER_PHRASE)
    comparisons = [((BALANCED_VARIED, "hme"), ("one_each", "hme")),
                   ((BALANCED_VARIED, "nn"), ("one_each", "nn")),
                   ((BALANCED_VARIED, "hme"), (BALANCED_VARIED, "nn")),
                   ((BALANCED_VARIED, "erased"), (BALANCED_VARIED, "hme"))]
    for left, right in comparisons:
        deltas = np.array([groups[left][s] - groups[right][s] for s in sorted(groups[left])])
        samples = np.random.default_rng(20261212).choice(deltas, (25000, len(deltas)))
        low, high = np.percentile(samples.mean(axis=1) * 100, [2.5, 97.5])
        yield left, right, deltas.mean() * 100, low, high


def evaluate(dest):
    digest = hashlib.sha256(Path(hme_engine.__file__).read_bytes()).hexdigest()
    if digest != ENGINE_SHA256:
        raise ValueError(f"Frozen study requires engine SHA-256 {ENGINE_SHA256}, found {digest}")
    rows = []
    excerpts = {}
    for session in range(SESSIONS):
        bank, cues = make_session(session)
        practice_keys = {tuple(encode_prefix(take)) for takes in bank.values() for take in takes}
        if any(tuple(encode_prefix(notes)) in practice_keys for _, notes in cues):
            raise ValueError(f"Practice and held-out cues overlap in session {session}")
        for condition in PRACTICE:
            results = run_arm(condition, bank, cues, with_audio=condition == BALANCED_VARIED)
            for cue, result in enumerate(results):
                audio = result.pop("audio", None)
                if audio:
                    if result["hme"] == result["nn"] == result["target"]:
                        excerpts.setdefault("agree", (session, cue, audio))
                    elif result["hme"] != result["nn"]:
                        excerpts.setdefault("split", (session, cue, audio))
                rows.append(dict(session=session, cue=cue, condition=condition, **result))

    counts, sessions = summarize(rows)
    clips = [excerpts[key] for key in ("agree", "split") if key in excerpts]
    summary = {"counts": counts, "audio": [[s, i, a["target"], a["hme"]["label"], a["nn"]["label"]]
                                           for s, i, a in clips]}
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "trials.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=TRIAL_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (dest / "session_results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(SESSION_FIELDS)
        writer.writerows(sessions)
    (dest / "summary.json").write_bytes(json.dumps(summary, indent=2).encode())
    (dest / "audio_input.json").write_bytes(json.dumps({"trials": [a for _, _, a in clips]}).encode())
    return summary, sessions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs/keyboard-recall"))
    summary, sessions = evaluate(parser.parse_args().out)
    print(json.dumps(summary, indent=2))
    for left, right, delta, low, high in paired_changes(sessions):
        print(f"{'/'.join(left)} minus {'/'.join(right)}: {delta:+.2f} pp (95% {low:+.2f} to {high:+.2f})")
