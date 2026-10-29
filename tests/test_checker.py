"""Tests for the SCE checker. Run with: python3 -m unittest discover tests"""

import pathlib
import unittest

from sce_check import check

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.md"))

# A diff of 1 file and 40 added lines: over the tiny-change limit.
DIFF = "diff --git a/zmq_manager.py b/zmq_manager.py\n--- a/zmq_manager.py\n+++ b/zmq_manager.py\n" + "".join(
    f"+line {i} set_mode timeout\n" for i in range(40)
)
TINY_DIFF = "diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n+def set_mode(timeout):\n+    pass\n"

GOOD = """### Summary

Retries containers that miss a mode change.

- **Adds:** retry with backoff when a container rejects a mode change.
- **Changes:** `set_mode()` to accept a `timeout`.
"""


def rules(errors):
    return {e.split("Rule ")[1].split(":")[0] for e in errors}


class ExamplesConform(unittest.TestCase):
    def test_there_are_examples(self):
        self.assertGreaterEqual(len(EXAMPLES), 5)

    def test_every_example_conforms(self):
        for path in EXAMPLES:
            with self.subTest(example=path.name):
                errors, _ = check(path.read_text(encoding="utf-8"))
                self.assertEqual(errors, [])

    def test_the_spec_example_conforms(self):
        spec = (ROOT / "spec" / "1.0.md").read_text(encoding="utf-8")
        example = spec.split("After, in SCE:")[1].split("```markdown", 1)[1].split("```", 1)[0]
        errors, _ = check(example, DIFF)
        self.assertEqual(errors, [])


class Rules(unittest.TestCase):
    def test_a_good_description_passes(self):
        self.assertEqual(check(GOOD, DIFF)[0], [])

    def test_missing_headline(self):
        self.assertIn("1.1", rules(check("### Summary\n\n- **Adds:** a thing.\n")[0]))

    def test_long_headline(self):
        long = "### Summary\n\n" + " ".join(["word"] * 16) + ".\n"
        self.assertIn("2.2", rules(check(long)[0]))

    def test_more_than_three_items_above_the_fold(self):
        text = GOOD + "- **Adds:** a.\n- **Adds:** b.\n"
        self.assertIn("1.2", rules(check(text)[0]))

    def test_more_changes_needs_three_items_above(self):
        text = GOOD + "\n<details>\n<summary>Details for reviewers</summary>\n\n**More changes**\n- **Adds:** tests.\n\n</details>\n"
        self.assertIn("1.6", rules(check(text)[0]))

    def test_verb_not_in_the_dictionary(self):
        text = "### Summary\n\nHeadline here.\n\n- **Updates:** the timeout.\n"
        self.assertIn("4.1", rules(check(text)[0]))

    def test_item_text_starting_with_its_own_verb(self):
        text = "### Summary\n\nHeadline here.\n\n- **Adds:** adds a retry.\n"
        self.assertIn("3.5", rules(check(text)[0]))

    def test_filler_words_em_dash_emoji_and_links(self):
        text = "### Summary\n\nA robust retry — nice \U0001F680 see [docs](http://example.com).\n"
        self.assertTrue({"3.10", "3.11"} <= rules(check(text)[0]))

    def test_empty_section_written_out(self):
        text = GOOD + "\n<details>\n<summary>Details for reviewers</summary>\n\n**Risks**\n- None identified.\n\n</details>\n"
        self.assertIn("2.6", rules(check(text)[0]))

    def test_repeated_item(self):
        text = "### Summary\n\nHeadline here.\n\n- **Adds:** a retry.\n- **Adds:** a retry.\n"
        self.assertIn("3.12", rules(check(text)[0]))

    def test_name_not_in_the_change(self):
        text = "### Summary\n\nChanges `unknown_function()` behavior.\n"
        self.assertIn("3.1", rules(check(text, DIFF)[0]))

    def test_name_in_the_author_text_counts(self):
        text = "### Summary\n\nChanges `retry_policy` behavior.\n"
        self.assertNotIn("3.1", rules(check(text, DIFF, "This PR updates retry_policy.")[0]))

    def test_tiny_change_has_headline_and_flags_only(self):
        self.assertIn("2.5", rules(check(GOOD, TINY_DIFF)[0]))
        self.assertEqual(check("### Summary\n\nAdds `set_mode()` with a `timeout`.\n", TINY_DIFF)[0], [])


if __name__ == "__main__":
    unittest.main()
