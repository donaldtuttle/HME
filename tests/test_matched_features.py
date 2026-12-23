"""Short checks of new development results, without running a full sweep in CI."""

import csv
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "experiments" / "matched_features_v1"
EVIDENCE = STUDY / "evidence"


class MatchedFeaturesTest(unittest.TestCase):
    def test_lock_and_coverage(self):
        lock = json.loads((EVIDENCE / "lock.json").read_text())
        for name, expected in lock["hashes"].items():
            self.assertEqual(hashlib.sha256((EVIDENCE / name).read_bytes()).hexdigest(), expected)
        self.assertLess(lock["tuning_seeds"][1], lock["heldout_seeds"][0])
        with (EVIDENCE / "rates.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        with (EVIDENCE / "summary.csv").open(newline="") as stream:
            summary = list(csv.DictReader(stream))
        self.assertEqual(len(summary), 10)
        self.assertEqual(len(rows), 2250)
        for item in summary:
            self.assertEqual(float(item["rho"]), lock["selected"][item["method"]])
            self.assertLessEqual(int(item["bytes"]), 266304)
            subset = [r for r in rows if (r["method"], r["cue"]) == (item["method"], item["cue"])]
            self.assertEqual([int(r["n"]) for r in subset], list(range(32, 257)))
            for r in subset:
                self.assertEqual(int(r["trials"]), 128 * int(r["n"]))
            fail = next((int(r["n"]) for r in subset
                         if int(r["hits"]) * 10 < 9 * int(r["trials"])), 257)
            self.assertEqual(fail - 1, int(item["cap90"]))

    def test_independent_spot_replay(self):
        subprocess.run([sys.executable, "verify.py", "evidence", "--jobs", "1"],
                       cwd=STUDY, check=True, timeout=120)


if __name__ == "__main__":
    unittest.main()
