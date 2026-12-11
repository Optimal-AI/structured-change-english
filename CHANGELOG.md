# Changelog

All notable changes to the standard, the checker and the GitHub Action are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- A `structured-change-english` skill in `skills/`, which writes and checks SCE descriptions, commit messages and agent reports. It installs as a Claude Code or Codex plugin from this repository.
- A website for the standard at [scespec.org](https://scespec.org), now linked from the README and from the package, plugin and citation metadata.

## [1.1.0] - 2026-12-09

The first public release. It includes everything listed under 1.0.0.

### Added

- SCE 1.1, section 8: commit messages. The subject is the headline as a command, change items are plain list lines, and flags are git trailers.
- `sce-check --commit` checks a commit message, and `--fix` with it replaces mapped verbs and deletes flag trailers that only say "None".
- A pre-commit hook, `sce-commit-msg`, that checks each commit message.
- Four commit message examples in `examples/commits/`.

### Fixed

- The checker no longer reports an item such as "**Adds:** `--fix` to the checker" as starting with a verb of its own.
- The GitHub Action escapes the checker's output in the job summary, so a description cannot add Markdown or HTML to it.

### Security

- Workflows run with a read-only token and Actions pinned to commit SHAs.
- `SECURITY.md` says how to report a vulnerability privately.

## [1.0.0] - Not released separately

### Added

- SCE 1.0: structure, length limits, writing rules, the seven change verbs, a template, an example and a conformance table.
- `sce-check`, a checker with no dependencies that reports each problem with its rule number. `--fix` makes the corrections that need no judgement.
- A benchmark in `bench/` that runs open-source models on real pull requests and compares free-form and SCE descriptions.
- A GitHub Action that checks a pull request description and writes the result to the job summary.
- Five examples written for open-source pull requests in Rust, Python, C++, Kotlin and Go.
