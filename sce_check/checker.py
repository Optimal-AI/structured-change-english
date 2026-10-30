#!/usr/bin/env python3
"""Check a change description against the rules of Structured Change English (SCE) 1.0
that a tool can check. See spec/1.0.md, section 7.

Usage:
    sce-check DESCRIPTION.md [--diff CHANGE.diff] [--context AUTHOR_TEXT.md] [--fix]
    python3 -m sce_check DESCRIPTION.md [--diff CHANGE.diff] [--context AUTHOR_TEXT.md] [--fix]

--diff      the unified diff of the change. Enables the name check (Rule 3.1) and the
            tiny-change check (Rule 2.5).
--context   text the author wrote, such as the PR title and body. Names in it also count.

Prints one line per problem. Exits 1 when any error is found, 0 otherwise.
Uses only the Python standard library.
"""

import argparse
import re
import sys

VERBS = ["Adds", "Changes", "Removes", "Renames", "Moves", "Fixes", "Deprecates"]
# Every form a writer might start item text with, including the mapped verbs (section 4.2).
VERB_FORMS = {
    "adds", "add", "added", "introduces", "creates",
    "changes", "change", "changed", "updates", "update", "modifies",
    "removes", "remove", "removed", "deletes", "drops",
    "renames", "rename", "renamed",
    "moves", "move", "moved",
    "fixes", "fix", "fixed",
    "deprecates", "deprecate", "deprecated",
}
FILLER = {
    "robust", "seamless", "seamlessly", "comprehensive", "leverage", "leverages",
    "enhance", "enhances", "ensure", "ensures", "streamline", "streamlines",
}
# A line that only says a section is empty: "None.", "- No concrete risks identified.", "**Exported API changed:** None"
NONE_RE = re.compile(
    r"^\s*(?:-\s*)?(?:\*\*[^*]+:\*\*\s*)?"
    r"(?:none|n/a|nothing|no(?:\s+\w+){0,2}?\s+(?:risks?|issues?|concerns?|problems?))"
    r"(?:\s+(?:identified|found|noted|known|expected))?\.?\s*$",
    re.I,
)
ITEM_RE = re.compile(r"^\s*[-*]\s+\*\*([A-Za-z]+):\*\*\s*(.*)$")
FLAG_RE = re.compile(r"^\s*\*\*([^*]+):\*\*\s*\S")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕]")
LINK_RE = re.compile(r"!?\[[^\]]*\]\([^)]*\)")
URL_RE = re.compile(r"https?://\S+")
HTML_RE = re.compile(r"<!--|</?(?!details\b|summary\b)[a-zA-Z][^>]*>")
CODE_RE = re.compile(r"`([^`]+)`")

TINY_MAX_FILES = 2
TINY_MAX_LINES = 30


def without_code(text):
    """The text with each inline code span replaced by one placeholder word."""
    return CODE_RE.sub("code", text)


def count_words(text):
    """Words as a reader counts them: markdown marks are not words, code spans are."""
    plain = re.sub(r"[*_`#>]", " ", text)
    return len([w for w in plain.split() if re.search(r"\w", w)])


def sentences(text):
    plain = without_code(text)
    return [s for s in re.split(r"(?<=[.!?])\s+", plain) if s.strip()]


def diff_stats(diff):
    files = len(re.findall(r"^diff --git ", diff, re.M)) or len(re.findall(r"^\+\+\+ ", diff, re.M))
    changed = sum(
        1 for line in diff.splitlines()
        if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---"))
    )
    return files, changed


def check(description, diff=None, context=""):
    errors, warnings = [], []
    err = lambda rule, msg: errors.append(f"ERROR Rule {rule}: {msg}")
    warn = lambda rule, msg: warnings.append(f"WARN  Rule {rule}: {msg}")

    body = description.split("### Summary", 1)[1] if "### Summary" in description else description
    above, _, below = body.partition("<details>")
    lines = [line.rstrip() for line in above.splitlines() if line.strip()]

    items = []      # (text including verb label, verb, rest, above_fold)
    flags = []
    headline = None
    for line in lines:
        m = ITEM_RE.match(line)
        if m:
            items.append((line, m.group(1), m.group(2), True))
        elif NONE_RE.match(line):
            err("2.6", f"empty section written out instead of left out: {line.strip()}")
        elif FLAG_RE.match(line):
            flags.append(line)
        elif headline is None and not line.lstrip().startswith(("-", "*", "#")):
            headline = line.strip()
        elif line.lstrip().startswith(("-", "*")):
            err("3.5", f"list item without a change verb label: {line.strip()}")

    for line in below.splitlines():
        m = ITEM_RE.match(line)
        if m:
            items.append((line, m.group(1), m.group(2), False))
        if NONE_RE.match(line) or re.match(r"^\s*-\s*None\b", line, re.I):
            err("2.6", f"empty section written out instead of left out: {line.strip()}")

    # Headline
    if not headline:
        err("1.1", "no headline")
    else:
        text = headline.replace("_(Inferred from code.)_", "").strip()
        if len(sentences(text)) > 1:
            err("2.2", f"headline is more than one sentence: {headline}")
        if count_words(text) > 15:
            err("2.2", f"headline has {count_words(text)} words, at most 15: {headline}")

    # Change items
    visible = [i for i in items if i[3]]
    if len(visible) > 3:
        err("1.2", f"{len(visible)} change items above the fold, at most 3")
    if len(visible) < 3 and any(not i[3] for i in items):
        err("1.6", f"'More changes' has items while only {len(visible)} are above the fold; move them up until there are 3")
    seen = set()
    for line, verb, rest, is_visible in items:
        if verb not in VERBS:
            err("4.1", f"'{verb}' is not a dictionary verb ({', '.join(VERBS)}): {line.strip()}")
        first = re.sub(r"[^A-Za-z]", "", rest.split()[0]).lower() if rest.split() else ""
        if first in VERB_FORMS:
            err("3.5", f"item text starts with a verb of its own ('{rest.split()[0]}'): {line.strip()}")
        if rest[:1].isupper() and not rest.startswith("`"):
            warn("3.5", f"item text should continue the label in lower case: {line.strip()}")
        limit = 15 if is_visible else 20
        words = count_words(f"{verb} {re.sub(r'[(][^)]*`[^)]*[)]$', '', rest)}")
        if words > limit:
            err("2.3", f"item has {words} words with its verb, at most {limit}: {line.strip()}")
        key = re.sub(r"\W+", " ", f"{verb} {rest}").strip().lower()
        if key in seen:
            err("3.12", f"item repeated: {line.strip()}")
        seen.add(key)

    # Length above the fold
    above_words = count_words("\n".join([headline or ""] + [i[0] for i in visible] + flags))
    if above_words > 70:
        err("2.1", f"{above_words} words above the fold, at most 70")
    elif above_words > 60:
        warn("2.1", f"{above_words} words above the fold, aim for about 60")

    # Sentences, filler, markup
    fields = [headline or ""] + [i[2] for i in items] + [
        line for line in below.splitlines()
        if line.strip() and not line.strip().startswith(("<", "**Risks**", "**More changes**", "**Unchanged**"))
    ]
    for field in fields:
        for s in sentences(field):
            if count_words(s) > 25:
                err("2.4", f"sentence has {count_words(s)} words, at most 25: {s.strip()}")
        plain = without_code(field)
        for word in re.findall(r"[A-Za-z]+", plain):
            if word.lower() in FILLER:
                err("3.10", f"filler word '{word}': {field.strip()}")
        if "—" in plain:
            err("3.11", f"em dash: {field.strip()}")
        if EMOJI_RE.search(plain):
            err("3.11", f"emoji: {field.strip()}")
        if LINK_RE.search(plain) or URL_RE.search(plain):
            err("3.11", f"link or URL outside backticks: {field.strip()}")
        if HTML_RE.search(plain):
            err("3.11", f"HTML: {field.strip()}")

    # Names and size, when the diff is given
    if diff is not None:
        haystack = diff + "\n" + context
        for name in sorted(set(CODE_RE.findall(description))):
            probe = re.sub(r"\(.*\)$", "", name).strip()
            if probe and probe not in haystack and probe.split("/")[-1] not in haystack:
                err("3.1", f"`{name}` does not appear in the change or the author's text")
        files, changed = diff_stats(diff)
        if files <= TINY_MAX_FILES and changed <= TINY_MAX_LINES and (items or below.strip()):
            err("2.5", f"tiny change ({files} files, {changed} changed lines) should have the headline and flags only")

    return errors, warnings


MAPPED_VERBS = {"Introduces": "Adds", "Creates": "Adds", "Updates": "Changes", "Modifies": "Changes",
                "Deletes": "Removes", "Drops": "Removes"}
SECTION_HEADINGS = {"**Risks**", "**More changes**", "**Unchanged**"}
FILE_SUFFIX_RE = re.compile(r"\s*\((?:`[^`]+`(?:,\s*)?)+\)\s*$")


def fix(description):
    """Make the corrections that need no judgement, and return the new description:

    - delete lines that only say a section is empty (Rule 2.6);
    - replace a mapped verb with its dictionary verb (section 4.2);
    - move "More changes" items above the fold until 3 are there (Rule 1.6);
    - delete section headings left with nothing under them, and an empty details block.
    """
    lines = [line for line in description.splitlines() if not NONE_RE.match(line)]

    for i, line in enumerate(lines):
        m = ITEM_RE.match(line)
        if m and m.group(1) in MAPPED_VERBS:
            lines[i] = line.replace(f"**{m.group(1)}:**", f"**{MAPPED_VERBS[m.group(1)]}:**", 1)

    fold = next((i for i, line in enumerate(lines) if line.strip() == "<details>"), len(lines))
    visible = [i for i in range(fold) if ITEM_RE.match(lines[i])]
    if "**More changes**" in (line.strip() for line in lines):
        start = [line.strip() for line in lines].index("**More changes**")
        while len(visible) < 3:
            item = next((i for i in range(start + 1, len(lines))
                         if ITEM_RE.match(lines[i]) or lines[i].strip() in SECTION_HEADINGS | {"</details>"}), None)
            if item is None or not ITEM_RE.match(lines[item]):
                break
            moved = FILE_SUFFIX_RE.sub("", lines.pop(item))
            if visible:
                at = visible[-1] + 1
            else:
                headline = next((i for i in range(fold) if lines[i].strip() and not lines[i].lstrip().startswith("#")), fold - 1)
                lines[headline + 1:headline + 1] = [""]
                at = headline + 2
            lines.insert(at, moved)
            visible = [i for i in range(len(lines)) if ITEM_RE.match(lines[i]) and i <= at]
            start += 1 if at < start else 0

    def section_is_empty(i):
        for line in lines[i + 1:]:
            if line.strip() in SECTION_HEADINGS or line.strip() == "</details>" or FLAG_RE.match(line):
                return True
            if line.strip():
                return False
        return True

    lines = [line for i, line in enumerate(lines) if not (line.strip() in SECTION_HEADINGS and section_is_empty(i))]

    text = "\n".join(lines)
    text = re.sub(r"<details>\s*(?:<summary>[^<]*</summary>\s*)?</details>\s*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n"


def main():
    parser = argparse.ArgumentParser(description="Check a description against SCE 1.0.")
    parser.add_argument("description")
    parser.add_argument("--diff")
    parser.add_argument("--context")
    parser.add_argument("--fix", action="store_true",
                        help="first make the corrections that need no judgement, and save them to the file")
    args = parser.parse_args()

    read = lambda path: open(path, encoding="utf-8").read() if path else None
    description = read(args.description)
    if args.fix:
        description = fix(description)
        with open(args.description, "w", encoding="utf-8") as f:
            f.write(description)
    errors, warnings = check(description, read(args.diff), read(args.context) or "")
    for line in errors + warnings:
        print(line)
    if not errors:
        print(f"OK: conforms to SCE 1.0 ({len(warnings)} warning(s)).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
