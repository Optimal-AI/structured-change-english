#!/usr/bin/env python3
"""Pick merged pull requests from popular open-source repositories for the benchmark.

Needs the GitHub CLI (`gh`), signed in. Writes bench/data/prs.jsonl and one diff per
pull request in bench/data/diffs/.

Usage:
    python3 bench/select_prs.py [--per-repo 3] [--since 2026-06-01]

A pull request is kept when:
- a person opened it, not a bot;
- it is not tiny (more than 2 files or more than 30 changed lines), so a description
  has changes to list;
- its diff is at most MAX_DIFF_CHARS, so it fits a small model's context window.
"""

import argparse
import json
import pathlib
import subprocess
import sys
import time

REPOS = [
    "tokio-rs/tokio", "rust-lang/cargo", "astral-sh/ruff", "astral-sh/uv",
    "psf/requests", "pallets/flask", "django/django", "fastapi/fastapi", "pydantic/pydantic",
    "gohugoio/hugo", "spf13/cobra", "prometheus/prometheus", "grafana/grafana",
    "facebook/react", "vitejs/vite", "sveltejs/svelte", "expressjs/express", "denoland/deno",
    "square/okhttp", "spring-projects/spring-boot", "apache/kafka",
    "fmtlib/fmt", "nlohmann/json", "rails/rails",
]
# The pull requests in examples/ were used to write the standard, so they are left out.
EXCLUDE = {"tokio-rs/tokio#8681", "psf/requests#7429", "fmtlib/fmt#4885", "square/okhttp#9636", "gohugoio/hugo#15471"}
MAX_DIFF_CHARS = 20_000
TINY_MAX_FILES = 2
TINY_MAX_LINES = 30

QUERY = """
query($q: String!) {
  search(query: $q, type: ISSUE, first: 40) {
    nodes { ... on PullRequest {
      number title body additions deletions changedFiles url
      author { __typename login }
    } }
  }
}
"""

DATA = pathlib.Path(__file__).parent / "data"


def gh(*args, attempts=3):
    """Run gh and return its output. Retries, because GitHub search sometimes fails for a moment."""
    for attempt in range(attempts):
        result = subprocess.run(["gh", *args], capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout
        print(f"gh failed ({result.stderr.strip()[:200]}), retrying", file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"gh {args[0]} failed {attempts} times")


def candidates(repo, since):
    q = f"repo:{repo} is:pr is:merged merged:>={since} sort:updated-desc"
    out = gh("api", "graphql", "-f", f"query={QUERY}", "-f", f"q={q}")
    return [n for n in json.loads(out)["data"]["search"]["nodes"] if n]


def keep(pr):
    author = pr.get("author") or {}
    if author.get("__typename") == "Bot" or author.get("login", "").endswith("[bot]"):
        return False
    changed = pr["additions"] + pr["deletions"]
    return pr["changedFiles"] > TINY_MAX_FILES or changed > TINY_MAX_LINES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-repo", type=int, default=3)
    parser.add_argument("--since", default="2026-06-01")
    args = parser.parse_args()

    (DATA / "diffs").mkdir(parents=True, exist_ok=True)
    out_path = DATA / "prs.jsonl"
    # Resume: keep what an earlier run picked and skip its repositories.
    picked = [json.loads(line) for line in out_path.open(encoding="utf-8")] if out_path.exists() else []
    done = {pr["id"].split("#")[0] for pr in picked}
    for repo in REPOS:
        if repo in done:
            continue
        count = 0
        for pr in candidates(repo, args.since):
            pr_id = f"{repo}#{pr['number']}"
            if count == args.per_repo or pr_id in EXCLUDE or not keep(pr):
                continue
            diff = gh("pr", "diff", str(pr["number"]), "--repo", repo)
            if len(diff) > MAX_DIFF_CHARS:
                continue
            name = f"{repo.replace('/', '__')}__{pr['number']}"
            (DATA / "diffs" / f"{name}.diff").write_text(diff, encoding="utf-8")
            picked.append({"id": pr_id, "name": name, "url": pr["url"], "title": pr["title"],
                           "body": pr["body"] or "", "files": pr["changedFiles"],
                           "changed_lines": pr["additions"] + pr["deletions"]})
            count += 1
        print(f"{repo}: {count}")
        with open(out_path, "w", encoding="utf-8") as f:
            for pr in picked:
                f.write(json.dumps(pr) + "\n")
    print(f"{len(picked)} pull requests")


if __name__ == "__main__":
    main()
