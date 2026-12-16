"""Verify the archived noisy 171-memory result from decisions, without rerunning a sweep."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np


STUDY = Path(__file__).resolve().parents[1] / "experiments" / "revised_write_v1"
EVIDENCE = STUDY / "evidence"


class RevisedWriteEvidenceTest(unittest.TestCase):
    def test_manifest_and_snapshot_replay(self):
        for name in ("verify_files.py", "replay.py"):
            subprocess.run([sys.executable, "-B", str(STUDY / name)], check=True, timeout=60)
        self.assertEqual((EVIDENCE / "bank-102530000.wl1").stat().st_size, 266304)
        lock = json.loads((EVIDENCE / "lock.json").read_bytes())
        for filename, expected in lock["hashes"].items():
            self.assertEqual(hashlib.sha256((STUDY / filename).read_bytes()).hexdigest(), expected)

    def test_recompute_sweep_capacities_from_packed_hits(self):
        with (EVIDENCE / "summary.csv").open(newline="", encoding="utf8") as stream:
            reported = {(r["split"], r["method"], r["cue"]): int(r["cap90"])
                        for r in csv.DictReader(stream)}
        loads = np.arange(32, 257)
        bit_count = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1).sum(1)
        for split, start, size in (("archive", 82530000, 128), ("fresh", 102530000, 256)):
            with np.load(EVIDENCE / (split + ".npz"), allow_pickle=False) as items:
                np.testing.assert_array_equal(items["seeds"], start + np.arange(size))
                counts, exact, hashes = items["counts"], items["decisions"], items["sign_sha256"]
                self.assertEqual(exact.shape, (size, 3, 2, 225, 32))
                np.testing.assert_array_equal(exact[:, 0], exact[:, 1])
                np.testing.assert_array_equal(hashes[:, 0], hashes[:, 1])
                np.testing.assert_array_equal(counts[:, 0], counts[:, 1])
                for name, expected in (("snapshot_bytes", 266304), ("field_budget", 266304),
                                       ("packed_budget", 250656)):
                    self.assertTrue(np.all(items[name] == expected))
                for i, model in enumerate(("revised", "packed", "original")):
                    for j, cue in enumerate(("noisy", "clean")):
                        hits = bit_count[exact[:, i, j]].sum(axis=-1)
                        np.testing.assert_array_equal(hits, counts[:, i, j, :, 0])
                        failures = loads[10 * hits.sum(axis=0) < 9 * loads * size]
                        cap = int(failures[0]) - 1 if len(failures) else 256
                        self.assertEqual(cap, reported[split, model, cue])
                        self.assertEqual(cap, ((86, 102) if i == 2 else (171, 203))[j])

    def test_separate_threshold_replication(self):
        report = json.loads((EVIDENCE / "boundary.json").read_bytes())
        with np.load(EVIDENCE / "boundary.npz", allow_pickle=False) as data:
            np.testing.assert_array_equal(data["seeds"], 142530000 + np.arange(2048))
            flags = data["decisions"]
            np.testing.assert_array_equal(flags[:, 0], flags[:, 1])
            np.testing.assert_array_equal(data["hashes"][:, 0], data["hashes"][:, 1])
            for j, n in enumerate((170, 171, 172)):
                hits = int(np.unpackbits(flags[:, 0, j], axis=-1)[:, :n].sum())
                row = report["loads"][str(n)]
                self.assertEqual(row["hits"], hits)
                self.assertEqual(row["words"], n * 2048)
                self.assertEqual(hits * 10 >= 9 * n * 2048, n <= 171)


if __name__ == "__main__":
    unittest.main()
