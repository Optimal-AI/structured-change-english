# Structured Change English

**Structured Change English (SCE)** is a standard for describing a code change, such as a pull request description, so that a busy person can read it in seconds and a coding agent can parse it without guessing.

Controlled languages such as ASD-STE100 tell a mechanic what to do. SCE tells a reviewer what changed.

Read the standard: **[SCE 1.0](spec/1.0.md)**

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

## Check a description

The checker tests every rule a tool can check and names the rule each problem breaks. It needs Python 3.10 or later and nothing else.

```bash
pip install sce-check
sce-check description.md --diff change.diff
```

`--diff` is optional. With it, the checker also confirms that every name in backticks appears in the change, and that a tiny change has only a headline and flags.

### In GitHub Actions

```yaml
on: pull_request

jobs:
  sce:
    runs-on: ubuntu-latest
    steps:
      - uses: structured-change-english/structured-change-english@v1
```

Set `fail-on-error: "false"` to report problems in the job summary without failing the check.

### With a coding agent

The [Optibot plugin for Claude Code](https://github.com/Optimal-AI/optibot-skill) includes a `structured-change-english` skill that writes and checks SCE descriptions from your diff.

## Versions

SCE uses semantic versioning. A new major version may change rules; a minor version only adds rules or clarifies them. See [CHANGELOG.md](CHANGELOG.md).

## Contributing

Proposals for new rules and clarifications are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The standard and examples are licensed under [CC BY 4.0](LICENSE-SPEC.md). The checker and the GitHub Action are licensed under the [MIT License](LICENSE).

Maintained by [Optimal AI](https://getoptimal.ai).
