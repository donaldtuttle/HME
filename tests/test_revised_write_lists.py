"""Check the explicit-list comparison independently of the production package."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments" / "revised_write_v1"


class ListControlTest(unittest.TestCase):
    def test_storage_and_shuffled_query_retrieval(self):
        source = """
            import numpy as np
            from list_control import capacity, evaluate, generate, select, store_pairs
            from benchmark import bank
            for seed in (82530000, 102530000, 142530000):
                for x, y in zip(generate(seed), bank(seed), strict=True):
                    np.testing.assert_array_equal(x, y)
            keys, values, noisy, _ = generate(20260219, 1009)
            for name, n, size in [('double', 260, 266248), ('double_bits', 512, 266248),
                                  ('single_bits', 1008, 266120)]:
                assert capacity(name) == n
                state = store_pairs(name, keys[:n], values[:n])
                assert sum(a.nbytes for a in state) == size
                assert all(a.flags.owndata for a in state)
                with np.testing.assert_raises(ValueError):
                    store_pairs(name, keys[:n+1], values[:n+1])
                # Permute writes independently of queries, then repeat one cue.
                order = np.random.default_rng(42).permutation(n)
                shuffled = store_pairs(name, keys[order], values[order])
                rows = np.r_[np.random.default_rng(43).permutation(n), 1, 1]
                answer, _ = select(shuffled, noisy[rows])
                np.testing.assert_array_equal(answer, values[rows])
                # Negative cosines are not treated as positive matches.
                same_key = np.vstack([-keys[0], keys[0], keys[0]])
                tie = store_pairs(name, same_key, values[:3])
                np.testing.assert_array_equal(select(tie, keys[:1])[0], values[1:2])
                assert evaluate(generate(102530000), name, 256, "noisy")[1] == 256
        """
        subprocess.run([sys.executable, "-B", "-c", textwrap.dedent(source)],
                       cwd=STUDY, env=dict(os.environ, HME_SOURCE=str(ROOT)), check=True, timeout=90)

    def test_reported_limits_and_shared_loads(self):
        with (STUDY / "evidence/plain_lists.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 39)
        for row in rows:
            self.assertEqual(int(row["queries"]), int(row["load"]) * int(row["banks"]))
            self.assertEqual(row["correct"], row["queries"])
            self.assertGreater(float(row["minimum_cosine_margin"]), 0.)
            self.assertLessEqual(int(row["retained_bytes"]), 266304)
        noisy = {(r["split"], r["format"], int(r["load"])): int(r["queries"])
                 for r in rows if r["cue"] == "noisy"}
        for name, n in (("double", 260), ("double_bits", 512), ("single_bits", 1008)):
            self.assertEqual(noisy["boundary", name, 171], 350208)
            self.assertEqual(noisy["fresh", name, 256], 65536)
            self.assertEqual(noisy["extended", name, n], 256*n)


if __name__ == "__main__":
    unittest.main()
