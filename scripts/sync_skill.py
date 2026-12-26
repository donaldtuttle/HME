"""Refresh the portable skill from the repository's authoritative package files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/hme"


def payload():
    metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    metadata = metadata.replace('readme = "README.md"', 'readme = "SKILL.md"')
    metadata = metadata.replace('["LICENSE", "LICENSE-NOTICE.md", "NOTICE.md"]', '["LICENSE.txt"]')
    metadata = metadata.replace('[tool.setuptools]\n', '[tool.setuptools]\npackage-dir = {"" = "scripts"}\n')
    yield "pyproject.toml", metadata.encode("utf-8")
    yield "LICENSE.txt", (ROOT / "LICENSE").read_bytes()
    for src in sorted(ROOT.glob("hme_*.py")):
        yield f"scripts/{src.name}", src.read_bytes()


if __name__ == "__main__":
    for name, data in payload():
        target = SKILL / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
