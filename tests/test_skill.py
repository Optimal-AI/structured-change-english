"""Tests for the skill in skills/ and the plugin manifests. Run with: python3 -m unittest discover tests"""

import json
import pathlib
import re
import unittest

from sce_check import __version__, check_commit

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "structured-change-english"

# The skill must work when its folder is copied on its own, so it carries copies of these files.
COPIES = {
    "references/sce-1.1.md": "spec/1.1.md",
    "scripts/check_sce.py": "sce_check/checker.py",
    "LICENSE": "LICENSE",
    "LICENSE-SPEC.md": "LICENSE-SPEC.md",
}


class SkillCopies(unittest.TestCase):
    def test_copies_match_their_source(self):
        for copy, source in COPIES.items():
            with self.subTest(copy=copy):
                self.assertEqual((SKILL / copy).read_bytes(), (ROOT / source).read_bytes(),
                                 f"run: cp {source} skills/structured-change-english/{copy}")


class SkillText(unittest.TestCase):
    TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    COMMITS = (SKILL / "references" / "commit-messages.md").read_text(encoding="utf-8")

    def test_names_files_that_exist(self):
        for name in ("references/sce-1.1.md", "references/commit-messages.md", "scripts/check_sce.py",
                     "LICENSE", "LICENSE-SPEC.md"):
            with self.subTest(name=name):
                self.assertIn(name, self.TEXT)
                self.assertTrue((SKILL / name).exists())

    def test_stays_small(self):
        # The description is in every session's context, and SKILL.md in every run's.
        description = re.search(r"^description: (.*)$", self.TEXT, re.M).group(1)
        self.assertLessEqual(len(description), 300)
        self.assertLessEqual(len(self.TEXT), 6000)

    def test_uses_no_fixed_temp_paths(self):
        self.assertNotIn("/tmp/", self.TEXT + self.COMMITS)

    def test_commit_message_example_conforms(self):
        example = self.COMMITS.split("Example:")[1].split("```text", 1)[1].split("```", 1)[0]
        self.assertEqual(check_commit(example), ([], []))


class PluginManifests(unittest.TestCase):
    def test_versions_match_the_checker(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        pyproject = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M).group(1)
        entry = next(p for p in market["plugins"] if p["name"] == plugin["name"])
        self.assertEqual({plugin["version"], entry["version"], pyproject}, {__version__})


if __name__ == "__main__":
    unittest.main()
