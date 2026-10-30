# Changelog

All notable changes to the standard, the checker and the GitHub Action are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - Unreleased

### Added

- SCE 1.0: structure, length limits, writing rules, the seven change verbs, a template, an example and a conformance table.
- `sce-check`, a checker with no dependencies that reports each problem with its rule number. `--fix` makes the corrections that need no judgement.
- A benchmark in `bench/` that runs open-source models on real pull requests and compares free-form and SCE descriptions.
- A GitHub Action that checks a pull request description and writes the result to the job summary.
- Five examples written for open-source pull requests in Rust, Python, C++, Kotlin and Go.
