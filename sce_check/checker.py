#!/usr/bin/env python3
"""Check a change description or a commit message against the rules of Structured Change
English (SCE) 1.1 that a tool can check. See spec/1.1.md, sections 7 and 8.12.

Usage:
    sce-check DESCRIPTION.md [--diff CHANGE.diff] [--context AUTHOR_TEXT.md] [--fix]
    sce-check --commit COMMIT_MSG [--diff CHANGE.diff] [--context AUTHOR_TEXT.md] [--fix]
    python3 -m sce_check ...

--commit    check a commit message (section 8). Lines that start with # are comments, as
            in git. Works as a commit-msg hook, which git calls with the message file.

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


def check_items(items, err, warn):
    """Rules 2.3, 3.5, 3.12 and 4.1 for change items: (line, verb, rest, is_first_three)."""
    seen = set()
    for line, verb, rest, is_visible in items:
        if verb not in VERBS:
            err("4.1", f"'{verb}' is not a dictionary verb ({', '.join(VERBS)}): {line.strip()}")
        first = re.sub(r"[^A-Za-z]", "", rest.split()[0]).lower() if rest.split() else ""
        if first in VERB_FORMS and not rest.startswith("`"):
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


def check_fields(fields, err):
    """Rules 2.4, 3.10 and 3.11 for each field of text."""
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


def check_names(text, diff, context, err):
    """Rule 3.1: every backticked name appears in the change or the author's text."""
    haystack = diff + "\n" + context
    for name in sorted(set(CODE_RE.findall(text))):
        probe = re.sub(r"\(.*\)$", "", name).strip()
        if probe and probe not in haystack and probe.split("/")[-1] not in haystack:
            err("3.1", f"`{name}` does not appear in the change or the author's text")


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
    check_items(items, err, warn)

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
    check_fields(fields, err)

    # Names and size, when the diff is given
    if diff is not None:
        check_names(description, diff, context, err)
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


# Commit messages (section 8)
SCISSORS = "# ------------------------ >8 ------------------------"
GIT_WRITTEN_RE = re.compile(r'^(?:Merge |Revert "|fixup! |squash! |amend! )')
COMMIT_ITEM_RE = re.compile(r"^[-*]\s+([A-Za-z]+):\s*(.*)$")
TRAILER_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9-]*):\s+\S")
FLAG_TRAILERS = {"Database-Migration", "Dependencies-Changed", "New-Env-Var", "API-Changed"}
# A subject that starts with one of these is not a command (Rule 8.1).
NOT_COMMANDS = {
    "adds", "added", "changes", "changed", "removes", "removed", "renames", "renamed",
    "moves", "moved", "fixes", "fixed", "deprecates", "deprecated",
    "introduces", "introduced", "creates", "created", "updates", "updated",
    "modifies", "modified", "deletes", "deleted", "drops", "dropped",
}
SUBJECT_MAX_CHARS = 72
BODY_MAX_CHARS = 72


def commit_lines(message):
    """The lines git keeps: no comment lines, nothing below the scissors line."""
    lines = []
    for line in message.splitlines():
        if line.startswith(SCISSORS):
            break
        if not line.startswith("#"):
            lines.append(line.rstrip())
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def paragraphs(lines):
    out, current = [], []
    for line in lines:
        if line.strip():
            current.append(line)
        elif current:
            out.append(current)
            current = []
    if current:
        out.append(current)
    return out


def check_commit(message, diff=None, context=""):
    """Check a commit message against section 8. Returns (errors, warnings)."""
    errors, warnings = [], []
    err = lambda rule, msg: errors.append(f"ERROR Rule {rule}: {msg}")
    warn = lambda rule, msg: warnings.append(f"WARN  Rule {rule}: {msg}")

    lines = commit_lines(message)
    if not lines:
        err("8.1", "no subject line")
        return errors, warnings
    subject = lines[0].strip()
    if GIT_WRITTEN_RE.match(subject):
        return errors, warnings

    # Subject
    if len(subject) > SUBJECT_MAX_CHARS:
        err("8.1", f"subject has {len(subject)} characters, at most {SUBJECT_MAX_CHARS}: {subject}")
    if count_words(subject) > 15:
        err("2.2", f"subject has {count_words(subject)} words, at most 15: {subject}")
    if len(sentences(subject)) > 1:
        err("8.1", f"subject is more than one sentence: {subject}")
    if subject.endswith("."):
        err("8.1", f"subject ends with a period: {subject}")
    first = re.sub(r"[^A-Za-z]", "", subject.split()[0]).lower()
    if first in NOT_COMMANDS:
        err("8.1", f"subject should be a command ('{subject.split()[0]}' is not): {subject}")
    if len(lines) > 1 and lines[1].strip():
        err("8.2", f"the second line is not empty: {lines[1].strip()}")

    # Body: reason paragraphs, change items, and the trailer block
    body = paragraphs(lines[1:])
    trailers = []
    if body and all(TRAILER_RE.match(line) or line[:1].isspace() for line in body[-1]):
        trailers = body.pop()
    reasons, items = [], []
    for para in body:
        if COMMIT_ITEM_RE.match(para[0]):
            for line in para:
                m = COMMIT_ITEM_RE.match(line)
                if m:
                    items.append([line, m.group(1), m.group(2)])
                elif line[:1].isspace() and items:
                    items[-1][0] += " " + line.strip()
                    items[-1][2] += " " + line.strip()
                else:
                    err("8.4", f"line in the change items that is not an item or indented: {line.strip()}")
        else:
            if items:
                err("8.3", f"reason after the change items: {para[0].strip()}")
            for line in para:
                if re.match(r"^\s*[-*]\s", line):
                    err("3.5", f"list item without a change verb label: {line.strip()}")
            reasons.append(" ".join(line.strip() for line in para))
    if len(sentences(" ".join(reasons))) > 3:
        warn("8.3", f"reason has {len(sentences(' '.join(reasons)))} sentences, aim for at most 3")

    for line in lines[2:]:
        if len(line) > BODY_MAX_CHARS and line not in trailers:
            warn("8.2", f"line has {len(line)} characters, aim for at most {BODY_MAX_CHARS}: {line.strip()}")

    check_items([(line, verb, rest, i < 3) for i, (line, verb, rest) in enumerate(items)], err, warn)

    # Trailers
    for line in trailers:
        m = TRAILER_RE.match(line)
        if not m or m.group(1) not in FLAG_TRAILERS:
            continue
        if NONE_RE.match(line.split(":", 1)[1]):
            err("2.6", f"empty flag written out instead of left out: {line.strip()}")
        if "`" in line:
            err("8.5", f"trailer value with backticks: {line.strip()}")

    # Plain text, sentences, filler
    fields = [subject] + [rest for _, _, rest in items] + reasons
    check_fields(fields, err)
    for field in fields:
        if "**" in without_code(field):
            err("8.6", f"Markdown in a commit message: {field.strip()}")

    if diff is not None:
        check_names("\n".join(lines), diff, context, err)
        files, changed = diff_stats(diff)
        if files <= TINY_MAX_FILES and changed <= TINY_MAX_LINES and items:
            err("8.7", f"tiny change ({files} files, {changed} changed lines) should have no change items")

    return errors, warnings


def fix_commit(message):
    """Make the corrections that need no judgement in a commit message, and return it:

    - delete flag trailers that only say "None" (Rule 2.6);
    - replace a mapped verb with its dictionary verb (section 4.2).
    """
    out = []
    for line in message.splitlines():
        m = TRAILER_RE.match(line)
        if m and m.group(1) in FLAG_TRAILERS and NONE_RE.match(line.split(":", 1)[1]):
            continue
        m = COMMIT_ITEM_RE.match(line)
        if m and m.group(1) in MAPPED_VERBS:
            line = line.replace(f"{m.group(1)}:", f"{MAPPED_VERBS[m.group(1)]}:", 1)
        out.append(line)
    return "\n".join(out).rstrip("\n") + "\n"


def main():
    parser = argparse.ArgumentParser(description="Check a description or a commit message against SCE 1.1.")
    parser.add_argument("description")
    parser.add_argument("--commit", action="store_true",
                        help="check a commit message (section 8), such as the file git passes to a commit-msg hook")
    parser.add_argument("--diff")
    parser.add_argument("--context")
    parser.add_argument("--fix", action="store_true",
                        help="first make the corrections that need no judgement, and save them to the file")
    args = parser.parse_args()

    read = lambda path: open(path, encoding="utf-8").read() if path else None
    description = read(args.description)
    if args.fix:
        description = (fix_commit if args.commit else fix)(description)
        with open(args.description, "w", encoding="utf-8") as f:
            f.write(description)
    errors, warnings = (check_commit if args.commit else check)(description, read(args.diff), read(args.context) or "")
    for line in errors + warnings:
        print(line)
    if not errors:
        print(f"OK: conforms to SCE 1.1 ({len(warnings)} warning(s)).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
