# Structured Change English

**Structured Change English (SCE)** is a format and a set of writing rules for describing a code change. People and coding agents both write and read these descriptions, so SCE gives them one shape that both can use. Each description has a one-sentence headline, up to three changes that each start with one of seven verbs, and a collapsed section with details.

Use it wherever a code change is described:

- a pull request or merge request description;
- a commit message;
- the report a coding agent gives after it changes code;
- a hand-off from one agent to another, or from an agent to the person who reviews its work.

Read the standard: **[SCE 1.1](spec/1.1.md)**

## What it looks like

```markdown
### Summary

Retries containers that miss a mode change. _(Inferred from code.)_

- **Adds:** retry with backoff when a container rejects a mode change.
- **Adds:** cancellation of older retries when a newer mode change arrives.
- **Changes:** `set_mode()` to accept a `timeout`.

<details>
<summary>Details for reviewers</summary>

**Core files:** `zmq_manager.py`

**Unchanged**
- `set_mode()` callers get the same return value on success.

</details>
```

- **A one-sentence headline** that says what the change does.
- **Up to 3 changes**, most important first, each starting with one of seven verbs.
- **Flags** a reader must not miss: migrations, dependencies, new environment variables, changed exported API.
- **A collapsed section** for reviewers: risks, core files, more changes, and what stayed the same.
- **About 60 words** above the fold. A tiny change gets the headline and flags only.

## The seven verbs

| Verb | Use it when |
|---|---|
| **Adds** | something exists that did not before |
| **Changes** | something works differently, and it was not wrong before |
| **Removes** | something no longer exists |
| **Renames** | the same thing has a new name |
| **Moves** | the same thing is in a new place |
| **Fixes** | something was wrong and now is right |
| **Deprecates** | something still works but is marked for removal |

More examples, written for real open-source pull requests in Rust, Python, C++, Kotlin and Go, are in [`examples/`](examples/).

## Commit messages

A commit message holds the same parts in plain text, in the layout git expects ([section 8](spec/1.1.md#8-commit-messages)):

```text
Retry containers that miss a mode change

Containers that restart during a mode change keep the old mode.

- Adds: retry with backoff when a container rejects a mode change.
- Changes: `set_mode()` to accept a `timeout`.

API-Changed: set_mode() (declaration changed)
```

- **The subject is the headline**, written as a command, at most 72 characters.
- **An optional reason** says why. Leave it out rather than guess.
- **Change items** are list lines with the verb and a colon, and no bold.
- **Flags are git trailers**, so `git log --format='%(trailers:key=API-Changed,valueonly)'` lists every exported API change.

Examples are in [`examples/commits/`](examples/commits/).

## Check a description

The checker tests every rule a tool can check and names the rule each problem breaks. It needs Python 3.10 or later and nothing else.

```bash
python3 -m sce_check description.md --diff change.diff
```

Add `--fix` to first make the corrections that need no judgement and save them to the file: it deletes sections that only say "None", replaces mapped verbs such as "Updates" with dictionary verbs, and moves "More changes" items up when fewer than 3 are above the fold.

`--diff` is optional. With it, the checker also confirms that every name in backticks appears in the change, and that a tiny change has only a headline and flags.

### Commit messages

```bash
python3 -m sce_check --commit .git/COMMIT_EDITMSG
```

Lines that start with `#` are comments, as in git. To check every commit as you write it, install the checker from this repository with `pip install .`, then put this in `.git/hooks/commit-msg` and make it executable:

```sh
#!/bin/sh
exec sce-check --commit "$1"
```

The repository also defines a [pre-commit](https://pre-commit.com/) hook, `sce-commit-msg`, for the `commit-msg` stage.

Merge commits, reverts, and `fixup!`, `squash!` and `amend!` commits are not checked.

### With a coding agent

The [Optibot plugin for Claude Code](https://github.com/Optimal-AI/optibot-skill) includes a `structured-change-english` skill that writes and checks SCE descriptions from your diff.

## Versions

SCE uses semantic versioning. A new major version may change rules; a minor version only adds rules or clarifies them. See [CHANGELOG.md](CHANGELOG.md).

## Contributing

Proposals for new rules and clarifications are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The standard and examples are licensed under [CC BY 4.0](LICENSE-SPEC.md). The checker and the GitHub Action are licensed under the [MIT License](LICENSE).

Created by Syed Ahmed. Maintained by [Optimal AI](https://getoptimal.ai).
