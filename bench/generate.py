#!/usr/bin/env python3
"""Write two descriptions for each benchmark pull request with one model: a free-form
description and an SCE description. The SCE description then goes through the checker,
and the model fixes what the checker reports, up to --repairs rounds. Before each check,
the checker's fix() makes the corrections that need no judgement; --no-fix turns that off.

Talks to any OpenAI-compatible chat API, such as Ollama, vLLM or a hosted provider.

Usage:
    python3 bench/generate.py --model qwen3:8b [--base-url http://localhost:11434/v1]

Set BENCH_API_KEY when the API needs a key. Output goes to bench/runs/<model>/, or
bench/runs/<model>-nofix/ with --no-fix:
    <pr>.freeform.md    the free-form description
    <pr>.sce.0.md       the SCE first draft
    <pr>.sce.md         the SCE description after the checker's repairs
A run that stops can be started again; finished pull requests are skipped.
"""

import argparse
import json
import os
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT.parent))
from sce_check.checker import check, fix  # noqa: E402

MAX_TOKENS = 1500
FENCE_RE = re.compile(r"^```[a-z]*\n(.*)\n```\s*$", re.S)


def chat(args, messages):
    # The cap stops a model that loops; a description never needs this many tokens.
    body = {"model": args.model, "messages": messages, "temperature": 0, "max_tokens": MAX_TOKENS}
    if args.no_think:
        body["reasoning_effort"] = "none"
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BENCH_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['BENCH_API_KEY']}"
    request = urllib.request.Request(f"{args.base_url}/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=900) as response:
        text = json.load(response)["choices"][0]["message"]["content"] or ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    m = FENCE_RE.match(text)
    return m.group(1).strip() if m else text


def pr_message(pr, diff):
    return (f"Title: {pr['title']}\n\nAuthor's description:\n{pr['body'].strip() or '(none)'}\n\n"
            f"Diff:\n```diff\n{diff}\n```")


def describe(args, prompts, pr, out, tidy):
    """Write both descriptions of one pull request and return the number of repair rounds."""
    diff = (ROOT / "data" / "diffs" / f"{pr['name']}.diff").read_text(encoding="utf-8")
    context = f"{pr['title']}\n{pr['body']}"
    user = pr_message(pr, diff)

    freeform = chat(args, [{"role": "system", "content": prompts["freeform"]}, {"role": "user", "content": user}])
    (out / f"{pr['name']}.freeform.md").write_text(freeform + "\n", encoding="utf-8")

    messages = [{"role": "system", "content": prompts["sce"]}, {"role": "user", "content": user}]
    sce = chat(args, messages)
    (out / f"{pr['name']}.sce.0.md").write_text(sce + "\n", encoding="utf-8")
    sce = tidy(sce)
    rounds = 0
    for rounds in range(1, args.repairs + 1):
        errors, _ = check(sce, diff, context)
        if not errors:
            rounds -= 1
            break
        messages += [{"role": "assistant", "content": sce},
                     {"role": "user", "content": "The SCE checker found these problems:\n" + "\n".join(errors)
                      + "\n\nFix them and reply with the whole corrected description only."}]
        sce = tidy(chat(args, messages))
    (out / f"{pr['name']}.sce.md").write_text(sce.rstrip("\n") + "\n", encoding="utf-8")
    return rounds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default="http://localhost:11434/v1")
    parser.add_argument("--repairs", type=int, default=2)
    parser.add_argument("--think", dest="no_think", action="store_false",
                        help="let a reasoning model think before it answers (off by default)")
    parser.add_argument("--no-fix", action="store_true", help="do not run the checker's fix() step")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    prompts = {name: (ROOT / "prompts" / f"{name}.md").read_text(encoding="utf-8") for name in ("freeform", "sce")}
    prs = [json.loads(line) for line in (ROOT / "data" / "prs.jsonl").open(encoding="utf-8")][: args.limit]
    out = ROOT / "runs" / (re.sub(r"[^\w.-]+", "_", args.model) + ("-nofix" if args.no_fix else ""))
    tidy = (lambda text: text) if args.no_fix else fix
    out.mkdir(parents=True, exist_ok=True)

    for i, pr in enumerate(prs, 1):
        if (out / f"{pr['name']}.sce.md").exists():
            continue
        started = time.time()
        try:
            rounds = describe(args, prompts, pr, out, tidy)
        except Exception as e:  # noqa: BLE001 - one failed pull request should not stop the run
            print(f"[{i}/{len(prs)}] {pr['id']}: failed ({e}), skipped", flush=True)
            continue
        print(f"[{i}/{len(prs)}] {pr['id']}: {time.time() - started:.0f}s, {rounds} repair round(s)", flush=True)




if __name__ == "__main__":
    main()
