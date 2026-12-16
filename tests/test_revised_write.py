"""Exercise the experimental writer against the checkout without changing shared imports."""

import os
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments" / "revised_write_v1"


class RevisedWriteTest(unittest.TestCase):
    def run_in_study(self, code):
        # Keep the experiment's local module names and BLAS settings out of the suite.
        env = dict(os.environ, HME_SOURCE=str(ROOT))
        script = "import sys\nsys.path.insert(0, sys.argv[1])\n" + textwrap.dedent(code)
        subprocess.run(
            [sys.executable, "-I", "-B", "-c", script, str(STUDY)],
            cwd=STUDY, env=env, check=True, timeout=90,
        )

    def test_original_projection_and_complementary_products(self):
        self.run_in_study("""
            from benchmark import RevisedField, bank, phase
            from hme_consolidation import ConsolidatingMemory
            import numpy as np

            keys, values, _, _ = bank(21010001)
            revised = RevisedField()
            original = ConsolidatingMemory(memory_size=129, dimension=129,
                                            use_hann_window=False, decay=0.)
            original.consolidate()
            z = phase(keys[:17])
            y = values[:17, :32] + 1j * values[:17, 32:]
            for i, row in enumerate(np.hstack((z, y))):
                original.write(row, gain=float(np.vdot(row, row).real))
                revised.write(keys[i], values[i])
            np.testing.assert_allclose(revised.moment(), original.moment(), atol=1e-12, rtol=0)
            expected = (z.T @ z.conj(), y.T @ z.conj(), y.T @ y.conj(), z.T @ z, y.T @ z)
            for block, reference in zip(revised.moments(), expected, strict=True):
                np.testing.assert_allclose(block, reference, atol=1e-9, rtol=0)
        """)

    def test_restored_bank_matches_packed_real_at_171(self):
        self.run_in_study("""
            from benchmark import RevisedField, PackedReal, bank, real_phase
            import numpy as np

            keys, values, noisy, clean = bank(21010002)
            field = RevisedField()
            packed = PackedReal()
            for i in range(171):
                field.write(keys[i], values[i])
                packed.write(keys[i], values[i])
                if i == 118:
                    image = field.to_bytes()
                    assert len(image) == 266304
                    resumed = RevisedField.from_bytes(image)
                elif i > 118:
                    resumed.write(keys[i], values[i])
            assert resumed.to_bytes() == field.to_bytes()
            assert packed.nbytes() == 250656
            cues = np.vstack((noisy[:171], clean[:171]))
            scores = resumed.scores(cues)
            reference = real_phase(cues) @ packed.fit().T
            np.testing.assert_allclose(scores, reference, atol=1e-9, rtol=0)
            np.testing.assert_array_equal(scores >= 0, reference >= 0)
            report = resumed.storage_report()
            assert report["retained_array_bytes"] == len(image)
            assert resumed.consolidated and resumed.write_count == 171
            assert resumed._engine is None and not hasattr(resumed, "__dict__")
            for key in ("records", "patterns", "payloads", "lineage_nodes", "lineage_edges"):
                assert report[key] == 0, key
            with np.testing.assert_raises(RuntimeError):
                resumed.retrieve(cues[0])
        """)

    def test_reject_malformed_snapshots_and_invalid_write(self):
        self.run_in_study("""
            from benchmark import RevisedField, bank
            import numpy as np
            import struct

            keys, values, _, _ = bank(21010003)
            field = RevisedField()
            field.write(keys[0], values[0])
            image = field.to_bytes()
            with np.testing.assert_raises(ValueError):
                field.write(keys[1], np.zeros(64))
            assert image == field.to_bytes()
            legacy = image[:13] + bytes(3) + image[16:]
            nonfinite = image[:48] + struct.pack("<d", np.nan) + image[56:]
            missing_marker = image[:56] + bytes(8) + image[64:]
            for bad in (image[:-1], image + b"x", legacy, nonfinite, missing_marker):
                with np.testing.assert_raises(ValueError):
                    RevisedField.from_bytes(bad)
        """)

    def test_old_collisions_are_resolved(self):
        self.run_in_study("""
            from validate import collision_tests

            result = collision_tests()
            history = result["changed_labels_171"]
            assert history["hits_A"] == history["hits_B"] == 171
            assert history["old_moment_relative_error"] < 1e-12
            assert abs(result["changed_keys_2"]["max_abs_P_difference"] - 4) < 1e-9
        """)


if __name__ == "__main__":
    unittest.main()
