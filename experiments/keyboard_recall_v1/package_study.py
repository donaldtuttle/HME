"""Build the downloadable study from its tracked source and evidence."""

import argparse
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
EVIDENCE = ROOT / "evidence" / "keyboard_recall_v1"

if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from experiments.keyboard_recall_v1.keyboard_takes import ENGINE_SHA256


def build(output, engine):
    # The distributed study always runs against the engine used for its evidence.
    if hashlib.sha256(engine.read_bytes()).hexdigest() != ENGINE_SHA256:
        raise ValueError("Pass --engine with the hme_engine.py recorded in the study README")
    files = [engine, ROOT / "LICENSE", ROOT / "NOTICE.md",
             STUDY / "README.md", STUDY / "keyboard_takes.py", STUDY / "render_guide.py",
             EVIDENCE / "trials.csv", EVIDENCE / "session_results.csv",
             EVIDENCE / "summary.json", EVIDENCE / "audio_input.json"]
    with TemporaryDirectory(dir=output.parent) as tmp:
        path = Path(tmp) / "study.zip"
        with ZipFile(path, "w") as archive:
            for source in files:
                name = "hme_engine.py" if source == engine else source.name
                info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
        path.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "demos/keyboard-recall/study.zip")
    parser.add_argument("--engine", type=Path, default=ROOT / "hme_engine.py")
    args = parser.parse_args()
    build(args.out, args.engine)
