# SCE commit messages

A commit message holds the same parts as a PR description, in plain text that git expects. Section 8 of `sce-1.1.md` has the full rules.

```text
<Subject: the headline as a command, at most 15 words and 72 characters, no period>

<Reason: why, at most 3 sentences. Leave it out if no reason is known; never guess.>

- <Verb>: <text, at most 15 words with the verb>
- <Verb>: <a longer item continues on the next line,
  indented by 2 spaces>

API-Changed: <name> (declaration changed)
```

- The subject is a command: "Retry containers that miss a mode change", not "Retries ..." or "Fixed ...". The second line is empty.
- Items use the verbs and rules from the skill, with the verb not bold. The `- ` marker is required: without it git reads `Verb: text` lines as trailers. Items 4 and up follow in the same list, at most 20 words each.
- Flags become trailers in the last block, one item per line, no backticks: `Database-Migration`, `Dependencies-Changed`, `New-Env-Var`, `API-Changed`. Keep any trailers the project uses, such as `Signed-off-by`.
- Plain text only: no bold, headings, links or HTML. Git deletes lines that start with `#`. Keep lines to 72 characters.
- A change of at most 2 files and 30 changed lines has a subject, an optional reason and trailers, but no items.

Example:

```text
Retry containers that miss a mode change

A busy container rejects a mode change and stays in the old mode.

- Adds: retry with backoff when a container rejects a mode change.
- Changes: `set_mode()` to accept a `timeout`.

API-Changed: set_mode() (declaration changed)
```

Save the message to `<work>/commit.txt` and run until it prints `OK`:

```bash
python3 <skill-dir>/scripts/check_sce.py --commit <work>/commit.txt --diff <work>/change.diff --context <work>/author.md --fix
```

Show the message to the user. Commit with `git commit -F <work>/commit.txt` only when they ask.
