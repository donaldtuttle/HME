"""Replay the keyboard study through the released HME engine and the raw cosine baseline."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import numpy as np

from experiments.keyboard_recall_v1 import keyboard_takes as study

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments/keyboard_recall_v1"
EVIDENCE = ROOT / "evidence/keyboard_recall_v1"
BUNDLE = ROOT / "demos/keyboard-recall/study.zip"
EVIDENCE_FILES = ("trials.csv", "session_results.csv", "summary.json", "audio_input.json")


def test_end_note_and_target_are_withheld_from_both_methods():
    bank, cues = study.make_session(0)
    _, notes = cues[0]
    other_ending = notes[:3] + [[57, 5.0, 0.9, 12]]
    features = study.encode_prefix(notes)
    assert features.shape == (16,)
    np.testing.assert_array_equal(features, study.encode_prefix(other_ending))
    first, second = study.run_arm(study.BALANCED_VARIED, bank, [("A", notes), ("B", other_ending)])
    for method in ("hme", "nn", "erased"):
        assert first[method] == second[method]


def test_practice_multiplicity_and_cosine_baseline():
    bank, cues = study.make_session(13)
    copies = study.practice_slots("one_A_eight_B_copies")
    assert copies.count(("A", 0)) == 1 and copies.count(("B", 0)) == 8
    assert len(set(study.practice_slots(study.BALANCED_VARIED))) == 16
    practice_keys = {tuple(study.encode_prefix(take)) for takes in bank.values() for take in takes}
    assert all(tuple(study.encode_prefix(notes)) not in practice_keys for _, notes in cues)
    # Score each individual stored take directly, independently of the batched NN code.
    for condition in study.PRACTICE:
        slots = study.practice_slots(condition)
        for (target, notes), result in zip(cues[:2], study.run_arm(condition, bank, cues[:2])):
            query = study.encode_prefix(notes)
            scores = []
            for label, index in slots:
                vector = study.encode_prefix(bank[label][index])
                scores.append(np.dot(vector, query) / (np.linalg.norm(vector) * np.linalg.norm(query)))
            assert result["target"] == target
            assert result["nn"] == slots[int(np.argmax(scores))][0]


def test_cross_phrase_ties_abstain_and_same_phrase_ties_choose_first():
    assert study.winning_index([1, 1, 0], ["A", "A", "B"]) == 0
    assert study.winning_index([1, 1 - 5e-13], ["A", "B"]) is None
    assert study.winning_index([1, 1 - 2e-12], ["A", "B"]) == 0


def test_audio_uses_the_selected_practice_takes():
    bank, cues = study.make_session(0)
    expected = json.loads((EVIDENCE / "audio_input.json").read_text())["trials"]
    trials = study.run_arm(study.BALANCED_VARIED, bank, [cues[1], cues[0]], with_audio=True)
    assert [row["audio"] for row in trials] == expected
    assert [(row["hme"], row["nn"]) for row in trials] == [("B", "B"), ("B", "A")]


def test_example_runs_from_outside_the_checkout(tmp_path):
    run = subprocess.run([sys.executable, "-I", str(ROOT / "examples/keyboard_recall.py")],
                         cwd=tmp_path, check=True, capture_output=True, text=True)
    assert run.stdout.splitlines() == [
        "Session 0, cue 1 | intended: low A (A3) | HME: low A (A3) | nearest neighbor: low A (A3)",
        "Session 0, cue 0 | intended: high G (G5) | HME: low A (A3) | nearest neighbor: high G (G5)",
    ]


def test_evidence_pairs_the_same_960_cues_in_each_condition():
    with (EVIDENCE / "trials.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {(str(s), str(i), "AB"[i % 2]) for s in range(24) for i in range(40)}
    assert len(rows) == 5 * len(expected)
    for condition in study.PRACTICE:
        subset = [r for r in rows if r["condition"] == condition]
        assert {(r["session"], r["cue"], r["target"]) for r in subset} == expected
        assert all(bool(r["erased"]) == (condition == study.BALANCED_VARIED) for r in subset)


def test_download_reproduces_all_four_evidence_files(tmp_path):
    assets = [ROOT / "LICENSE", ROOT / "NOTICE.md", EXPERIMENT / "README.md",
              EXPERIMENT / "keyboard_takes.py", EXPERIMENT / "render_guide.py",
              *(EVIDENCE / name for name in EVIDENCE_FILES)]
    with ZipFile(BUNDLE) as archive:
        assert sorted(archive.namelist()) == sorted(["hme_engine.py", *(p.name for p in assets)])
        assert hashlib.sha256(archive.read("hme_engine.py")).hexdigest() == study.ENGINE_SHA256
        for path in assets:
            assert archive.read(path.name) == path.read_bytes()
        archive.extractall(tmp_path)
    # Run the standalone download against its bundled engine, including on future checkouts.
    subprocess.run([sys.executable, "keyboard_takes.py", "--out", "rerun"], cwd=tmp_path,
                   check=True, capture_output=True, text=True, timeout=180)
    for name in EVIDENCE_FILES:
        assert (tmp_path / "rerun" / name).read_bytes() == (EVIDENCE / name).read_bytes(), name
