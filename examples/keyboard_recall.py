"""Replay the two guided MP3 cues through HME and nearest neighbor using NumPy."""

from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiments.keyboard_recall_v1.keyboard_takes import BALANCED_VARIED, make_session, run_arm


def replay():
    bank, cues = make_session(0)
    # The guide plays session 0's first joint success, then its first disagreement.
    cue_numbers = (1, 0)
    selections = run_arm(BALANCED_VARIED, bank, [cues[i] for i in cue_numbers])
    return zip(cue_numbers, selections)


if __name__ == "__main__":
    endings = {"A": "high G (G5)", "B": "low A (A3)", None: "tie"}
    for cue, selection in replay():
        print(f"Session 0, cue {cue} | intended: {endings[selection['target']]} | "
              f"HME: {endings[selection['hme']]} | nearest neighbor: {endings[selection['nn']]}")
