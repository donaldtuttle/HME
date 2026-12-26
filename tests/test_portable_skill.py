"""Keep the standalone skill aligned with the source and licensing notices."""

import re
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
SYNC = runpy.run_path(str(ROOT / "scripts/sync_skill.py"))


class PortableSkillTests(unittest.TestCase):
    def test_runtime_matches_source(self):
        skill = SYNC["SKILL"]
        files = dict(SYNC["payload"]())
        for name, data in files.items():
            with self.subTest(name=name):
                self.assertEqual((skill / name).read_bytes(), data)
        actual = {p.relative_to(skill).as_posix() for p in (skill / "scripts").rglob("*.py")}
        self.assertEqual(actual, {name for name in files if name.endswith(".py")})

    def test_skill_version_and_setup(self):
        doc = (SYNC["SKILL"] / "SKILL.md").read_text(encoding="utf-8")
        project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = re.search(r'^version = "([^"]+)"', project, re.MULTILINE).group(1)
        self.assertIn(f'  version: "{version}"', doc.split("---", 2)[1])
        self.assertIn("python -m pip install .", doc)
        for link in re.findall(r"\]\(([^)]+)\)", doc):
            if "://" not in link:
                self.assertTrue((SYNC["SKILL"] / link).is_file(), link)

    def test_license_metadata_uses_spdx(self):
        # Setuptools ends support for the older table and classifiers in February 2027.
        for path in (ROOT / "pyproject.toml", SYNC["SKILL"] / "pyproject.toml"):
            project = path.read_text(encoding="utf-8")
            self.assertRegex(project, r'(?m)^license = "[^"]+"$')
            self.assertNotIn("License ::", project)
            files = re.search(r"^license-files = \[(.+)\]$", project, re.MULTILINE).group(1)
            for name in re.findall(r'"([^"]+)"', files):
                self.assertTrue((path.parent / name).is_file(), name)
