#!/usr/bin/env python3
"""Score the descriptions that generate.py wrote for one model.

Usage:
    python3 bench/score.py --model qwen3:8b [--no-fix] [--list]

For each description it counts code names that do not appear in the pull request. The
pull request is its diff, its title and the author's description.

- A "name not as written" is a code name whose exact text is not in the pull request,
  such as `Client.connect` when the pull request only has `connect`. SCE Rule 3.1
  forbids these, but the thing named may be real.
- An "invented name" is one whose last part, such as `connect` in `Client.connect`, is not
  in the pull request at all, not even as a file name (`NumberToHumanConverter` for
  `number_to_human_converter.rb` counts as found). These name something the change does
  not contain.

A code name is text in backticks, or a word shaped like code outside backticks:
snake_case, lowerCamelCase, `a::b`, or a call such as `load()`.

--list prints every invented name with its pull request, for checking by hand.
Writes bench/results/<model>.json and prints a Markdown table.
"""

import argparse
import json
import pathlib
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT.parent))
from sce_check.checker import check, count_words  # noqa: E402

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
# Code-shaped words outside backticks.
BARE_RE = re.compile(
    r"\b(?:[A-Za-z_]\w*(?:::|\.)[A-Za-z_]\w*(?:(?:::|\.)[A-Za-z_]\w*)*\(\)"  # a.b() or a::b()
    r"|[A-Za-z_]\w*::[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*"                        # a::b
    r"|[a-z]+[A-Z]\w*"                                                      # lowerCamelCase
    r"|[A-Za-z]+_[A-Za-z_0-9]*[A-Za-z0-9]"                                  # snake_case
    r"|[A-Za-z_]\w*\(\))"                                                   # load()
)
URL_RE = re.compile(r"https?://\S+")


def code_names(text):
    names = set(BACKTICK_RE.findall(text))
    outside = URL_RE.sub(" ", BACKTICK_RE.sub(" ", text))
    names.update(BARE_RE.findall(outside))
    return names


def last_part(name):
    name = re.sub(r"\(.*\)$", "", name.strip()).strip()
    return re.split(r"::|\.|/|#", name)[-1] if name else ""


def judge(name, haystack):
    """'ok', 'not_as_written' or 'invented'."""
    probe = re.sub(r"\(.*\)$", "", name).strip()
    if not probe or probe in haystack or probe.split("/")[-1] in haystack:
        return "ok"
    part = last_part(name)
    # Text in backticks that is not a code name, such as a sentence or a number, is not judged.
    snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", part).lower()
    if not re.fullmatch(r"[A-Za-z_][\w-]*", part or "") or part in haystack or snake in haystack:
        return "not_as_written"
    return "invented"


def above_fold_words(text):
    body = text.split("### Summary", 1)[-1]
    return count_words(body.split("<details>", 1)[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--no-fix", action="store_true", help="score the run made with generate.py --no-fix")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()

    run = ROOT / "runs" / (re.sub(r"[^\w.-]+", "_", args.model) + ("-nofix" if args.no_fix else ""))
    prs = [json.loads(line) for line in (ROOT / "data" / "prs.jsonl").open(encoding="utf-8")]
    prs = [pr for pr in prs if (run / f"{pr['name']}.sce.md").exists()]
    kinds = {"freeform": "Free-form", "sce.0": "SCE first draft", "sce": "SCE after the checker"}
    stats = {kind: {"descriptions": 0, "with_invented": 0, "invented": 0, "with_not_as_written": 0,
                    "words": [], "passes_checker": 0} for kind in kinds}
    listing = []

    for pr in prs:
        diff = (ROOT / "data" / "diffs" / f"{pr['name']}.diff").read_text(encoding="utf-8")
        context = f"{pr['title']}\n{pr['body']}"
        haystack = diff + "\n" + context
        for kind in kinds:
            text = (run / f"{pr['name']}.{kind}.md").read_text(encoding="utf-8")
            verdicts = {name: judge(name, haystack) for name in code_names(text)}
            invented = [n for n, v in verdicts.items() if v == "invented"]
            s = stats[kind]
            s["descriptions"] += 1
            s["invented"] += len(invented)
            s["with_invented"] += bool(invented)
            s["with_not_as_written"] += any(v != "ok" for v in verdicts.values())
            s["words"].append(count_words(text) if kind == "freeform" else above_fold_words(text))
            s["passes_checker"] += not check(text, diff, context)[0]
            listing += [(pr["id"], kind, n) for n in invented]

    results = {}
    for kind, s in stats.items():
        n = s["descriptions"] or 1
        results[kind] = {
            "descriptions": s["descriptions"],
            "with_invented_name_pct": round(100 * s["with_invented"] / n, 1),
            "invented_names": s["invented"],
            "with_name_not_as_written_pct": round(100 * s["with_not_as_written"] / n, 1),
            "median_words": statistics.median(s["words"]) if s["words"] else 0,
            "passes_checker_pct": round(100 * s["passes_checker"] / n, 1),
        }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{run.name}.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    print(f"Model: {args.model}{' without fix()' if args.no_fix else ''}, {len(prs)} pull requests\n")
    print("| | With an invented name | Invented names | With a name not as written | Median words* | Passes the SCE checker |")
    print("|---|---|---|---|---|---|")
    for kind, r in results.items():
        print(f"| {kinds[kind]} | {r['with_invented_name_pct']}% | {r['invented_names']} | "
              f"{r['with_name_not_as_written_pct']}% | {r['median_words']} | {r['passes_checker_pct']}% |")
    print("\n*Free-form: the whole description. SCE: above the fold.")
    if args.list:
        print()
        for pr_id, kind, name in listing:
            print(f"{pr_id}\t{kind}\t{name}")


if __name__ == "__main__":
    main()
