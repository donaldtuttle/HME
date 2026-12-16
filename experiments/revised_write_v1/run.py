"""Verify an isolated copy of the study, or regenerate results in a new directory."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
HISTORY = ROOT / "experiments/matched_features_v1/evidence/decisions.bin.gz"


def execute(folder, script, *args):
    subprocess.run(
        [sys.executable, "-B", script, *map(str, args)],
        cwd=folder, env=dict(os.environ, HME_SOURCE=str(ROOT)), check=True,
    )


def check_results(folder):
    evidence = folder / "evidence"
    with (evidence / "summary.csv").open(encoding="utf-8", newline="") as stream:
        summary = {(r["split"], r["method"], r["cue"]): int(r["cap90"])
                   for r in csv.DictReader(stream)}
    for split in ("archive", "fresh"):
        noisy = summary[split, "revised", "noisy"]
        if noisy < 171:
            raise ValueError(f"{split} fell below the 171-memory target")
        for cue in ("clean", "noisy"):
            if summary[split, "revised", cue] != summary[split, "packed", cue]:
                raise ValueError(f"{split} and {cue} disagree with packed real")
    result = json.loads((evidence / "boundary.json").read_text(encoding="utf-8"))
    if not result["loads"]["171"]["rate"] >= .90:
        raise ValueError("Follow-up at 171 failed")
    print("Both sweeps and the separate 171-memory check passed.")


def run(folder, regenerate):
    if regenerate:
        # Copy only the code and design. No archived decisions enter the fitting path.
        folder.mkdir(parents=True, exist_ok=False)
        for src in [*STUDY.glob("*.py"), STUDY / "PLAN.md"]:
            shutil.copy2(src, folder)
        execute(folder, "benchmark.py")
        execute(folder, "boundary.py")
        execute(folder, "replay.py", "--build")
        execute(folder, "timing.py")
    else:
        shutil.copytree(STUDY, folder, ignore=shutil.ignore_patterns("__pycache__"))
        execute(folder, "replay.py")
        execute(folder, "boundary.py", "--rescore")
    execute(folder, "validate.py")
    execute(folder, "analyze.py")
    execute(folder, "verify_prior.py", HISTORY)
    check_results(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", type=Path, metavar="OUT", help="Recompute all banks in a new output directory")
    args = parser.parse_args()
    execute(STUDY, "verify_files.py")
    if args.rerun is None:
        with TemporaryDirectory() as tmp:
            run(Path(tmp) / "study", False)
    else:
        dest = args.rerun.resolve()
        if dest.is_relative_to(STUDY):
            parser.error("Choose a new directory outside the tracked study")
        run(dest, True)
