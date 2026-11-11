"""Tests for the SCE checker. Run with: python3 -m unittest discover tests"""

import pathlib
import unittest

from sce_check import check, check_commit, fix, fix_commit

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.md"))
COMMIT_EXAMPLES = sorted((ROOT / "examples" / "commits").glob("*.txt"))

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
        for version in ("1.0", "1.1"):
            with self.subTest(version=version):
                spec = (ROOT / "spec" / f"{version}.md").read_text(encoding="utf-8")
                example = spec.split("After, in SCE:")[1].split("```markdown", 1)[1].split("```", 1)[0]
                errors, _ = check(example, DIFF)
                self.assertEqual(errors, [])

    def test_every_commit_example_conforms(self):
        self.assertGreaterEqual(len(COMMIT_EXAMPLES), 3)
        for path in COMMIT_EXAMPLES:
            with self.subTest(example=path.name):
                self.assertEqual(check_commit(path.read_text(encoding="utf-8")), ([], []))

    def test_the_spec_commit_example_conforms(self):
        spec = (ROOT / "spec" / "1.1.md").read_text(encoding="utf-8")
        example = spec.split("### 8.11 Example")[1].split("```text", 1)[1].split("```", 1)[0]
        self.assertEqual(check_commit(example, DIFF), ([], []))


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

    def test_empty_flag_and_no_risks_written_out(self):
        for line in ("**Exported API changed:** None", "- No concrete risks identified.", "- No known issues."):
            with self.subTest(line=line):
                above = GOOD + "\n" + line + "\n" if line.startswith("**") else GOOD
                below = "" if line.startswith("**") else f"\n<details>\n<summary>Details</summary>\n\n**Risks**\n{line}\n\n</details>\n"
                self.assertIn("2.6", rules(check(above + below)[0]))

    def test_unchanged_item_that_starts_with_no_is_kept(self):
        text = GOOD + "\n<details>\n<summary>Details</summary>\n\n**Unchanged**\n- No caller needs a code change.\n\n</details>\n"
        self.assertNotIn("2.6", rules(check(text)[0]))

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


class Fix(unittest.TestCase):
    MESSY = """### Summary

Retries containers that miss a mode change.

- **Introduces:** retry with backoff when a container rejects a mode change.

**Exported API changed:** None

<details>
<summary>Details for reviewers</summary>

**Risks**
- No concrete risks identified.

**Core files:** `zmq_manager.py`

**More changes**
- **Changes:** `set_mode()` to accept a `timeout` (`zmq_manager.py`)

**Unchanged**
- None.

</details>
"""

    def test_fixes_what_needs_no_judgement(self):
        fixed = fix(self.MESSY)
        self.assertEqual(check(fixed, DIFF)[0], [])
        self.assertIn("- **Adds:** retry with backoff", fixed)
        self.assertIn("- **Changes:** `set_mode()` to accept a `timeout`\n", fixed)
        for gone in ("None", "No concrete risks", "**Risks**", "**More changes**", "**Unchanged**"):
            self.assertNotIn(gone, fixed)
        self.assertIn("**Core files:** `zmq_manager.py`", fixed)

    def test_moves_items_up_to_an_empty_fold(self):
        text = "### Summary\n\nHeadline here.\n\n<details>\n<summary>Details</summary>\n\n**More changes**\n- **Adds:** a retry (`a.py`)\n\n</details>\n"
        self.assertEqual(fix(text), "### Summary\n\nHeadline here.\n\n- **Adds:** a retry\n")

    def test_leaves_a_conforming_description_alone(self):
        self.assertEqual(fix(GOOD), GOOD)
        for path in EXAMPLES:
            with self.subTest(example=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(fix(text).strip(), text.strip())


GOOD_COMMIT = """Retry containers that miss a mode change

Containers that restart during a mode change keep the old mode.

- Adds: retry with backoff when a container rejects a mode change.
- Changes: `set_mode()` to accept a `timeout`.

API-Changed: set_mode() (declaration changed)
Signed-off-by: A Person <a@example.com>
"""


class CommitRules(unittest.TestCase):
    def test_a_good_commit_message_passes(self):
        self.assertEqual(check_commit(GOOD_COMMIT, DIFF), ([], []))

    def test_comments_and_the_scissors_line_are_ignored(self):
        text = "# Please enter the commit message\n" + GOOD_COMMIT + (
            "# ------------------------ >8 ------------------------\n- Updates: robust things.\n")
        self.assertEqual(check_commit(text, DIFF), ([], []))

    def test_missing_subject(self):
        self.assertIn("8.1", rules(check_commit("# only a comment\n")[0]))

    def test_subject_that_is_not_a_command(self):
        for subject in ("Adds retry with backoff", "Fixed the retry", "Updates the timeout"):
            with self.subTest(subject=subject):
                self.assertIn("8.1", rules(check_commit(subject + "\n")[0]))

    def test_subject_too_long_or_ending_with_a_period(self):
        self.assertIn("8.1", rules(check_commit("Retry " + "x" * 70 + "\n")[0]))
        self.assertIn("2.2", rules(check_commit(" ".join(["word"] * 16) + "\n")[0]))
        self.assertIn("8.1", rules(check_commit("Retry containers.\n")[0]))

    def test_second_line_not_empty(self):
        self.assertIn("8.2", rules(check_commit("Retry containers\nmore text\n")[0]))

    def test_reason_after_the_items(self):
        text = "Retry containers\n\n- Adds: a retry.\n\nThe reason comes last.\n"
        self.assertIn("8.3", rules(check_commit(text)[0]))

    def test_item_verb_not_in_the_dictionary_or_bold(self):
        self.assertIn("4.1", rules(check_commit("Retry containers\n\n- Updates: the timeout.\n")[0]))
        self.assertIn("8.6", rules(check_commit("Retry containers\n\n- **Adds:** a retry.\n")[0]))

    def test_list_line_without_a_verb(self):
        text = "Retry containers\n\nThe reason.\n- a note\n"
        self.assertIn("3.5", rules(check_commit(text)[0]))

    def test_wrapped_item_is_one_item(self):
        text = "Retry containers\n\n- Adds: retry with backoff when a container\n  rejects a mode change.\n"
        self.assertEqual(check_commit(text), ([], []))
        long = "Retry containers\n\n- Adds: " + " ".join(["word"] * 10) + "\n  " + " ".join(["word"] * 10) + "\n"
        self.assertIn("2.3", rules(check_commit(long)[0]))

    def test_items_after_the_third_may_be_longer(self):
        items = "".join(f"- Adds: item {i}.\n" for i in range(3))
        text = "Retry containers\n\n" + items + "- Adds: " + " ".join(["word"] * 17) + "\n"
        self.assertEqual(check_commit(text)[0], [])

    def test_item_text_may_start_with_a_backticked_name(self):
        self.assertEqual(check_commit("Add a step\n\n- Adds: `--fix` to the checker.\n")[0], [])

    def test_flag_trailers(self):
        self.assertIn("2.6", rules(check_commit("Retry containers\n\nAPI-Changed: None\n")[0]))
        self.assertIn("8.5", rules(check_commit("Retry containers\n\nAPI-Changed: `set_mode()` (removed)\n")[0]))

    def test_url_allowed_in_trailers_only(self):
        self.assertEqual(check_commit("Retry containers\n\nLink: https://example.com/1\n")[0], [])
        self.assertIn("3.11", rules(check_commit("Retry containers\n\nSee https://example.com/1 for more.\n")[0]))

    def test_filler_words(self):
        self.assertIn("3.10", rules(check_commit("Make retries robust\n")[0]))

    def test_name_not_in_the_change(self):
        self.assertIn("3.1", rules(check_commit("Retry `unknown_function()`\n", DIFF)[0]))

    def test_tiny_change_has_no_items(self):
        self.assertIn("8.7", rules(check_commit("Add set_mode\n\n- Adds: a `timeout`.\n", TINY_DIFF)[0]))
        self.assertEqual(check_commit("Add set_mode\n\nCallers need a timeout.\n", TINY_DIFF)[0], [])

    def test_messages_git_writes_are_not_checked(self):
        for subject in ('Merge branch \'main\' into feature.', 'Revert "Adds a thing."', "fixup! Adds a thing."):
            with self.subTest(subject=subject):
                self.assertEqual(check_commit(subject + "\n"), ([], []))


class FixCommit(unittest.TestCase):
    def test_fixes_what_needs_no_judgement(self):
        messy = "Retry containers\n\n- Updates: the timeout.\n- Introduces: a retry.\n\nAPI-Changed: None\nSigned-off-by: A <a@example.com>\n"
        fixed = fix_commit(messy)
        self.assertEqual(fixed, "Retry containers\n\n- Changes: the timeout.\n- Adds: a retry.\n\nSigned-off-by: A <a@example.com>\n")
        self.assertEqual(check_commit(fixed)[0], [])

    def test_leaves_a_conforming_message_alone(self):
        self.assertEqual(fix_commit(GOOD_COMMIT), GOOD_COMMIT)
