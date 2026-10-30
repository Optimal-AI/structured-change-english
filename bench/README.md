# Benchmark: invented names

This benchmark measures how often a model's description of a pull request names code that is not in the pull request, with and without SCE.

It uses small and open-source models on purpose. A change description should be cheap to write, so SCE has to work with the cheapest model that can do the job.

## What it does

1. `select_prs.py` picks recent merged pull requests from popular open-source repositories and saves their diffs. It skips bots, tiny changes, and diffs over 20,000 characters.
2. `generate.py` has one model write two descriptions of each pull request from the same title, author's description and diff:
   - a free-form description, from a plain "describe this change for reviewers" prompt;
   - an SCE description, from the SCE writing rules. The SCE checker then runs, and the model fixes what it reports, up to 2 rounds.
3. `score.py` counts the code names in each description that are not in the pull request.

A name is **invented** when its last part, such as `connect` in `Client.connect`, appears nowhere in the diff, the title or the author's description. A name is **not as written** when the whole name is missing but its last part is there. SCE Rule 3.1 forbids both.

## Run it

You need Python 3.10 or later, the GitHub CLI signed in, and any OpenAI-compatible model server, such as [Ollama](https://ollama.com).

```bash
ollama pull qwen3:8b
python3 bench/select_prs.py
python3 bench/generate.py --model qwen3:8b
python3 bench/score.py --model qwen3:8b --list
```

For a hosted model, pass `--base-url` and set `BENCH_API_KEY`.

## Limits

- Code names outside backticks are found by their shape (snake_case, lowerCamelCase, `a::b`, `load()`), so some names written as plain words are missed.
- A name that appears in the pull request is not checked for being used correctly.
- Pull requests are picked by date, not at random, and only ones small enough for a small model's context window.

Results from October 2026 are in [RESULTS.md](RESULTS.md).
