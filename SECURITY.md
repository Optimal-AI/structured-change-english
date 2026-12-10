# Security policy

## Report a vulnerability

Report a security problem privately. Do not open a public issue.

- On GitHub, open the **Security** tab of this repository and choose **Report a vulnerability**.
- Or email support@getoptimal.ai with "Security" in the subject.

Say what you found, how to reproduce it, and which version or commit you used.

## What is in scope

- `sce-check`, the checker in `sce_check/`.
- The GitHub Action in `action.yml`.
- The pre-commit hook in `.pre-commit-hooks.yaml`.
- The workflows in `.github/`.

The text of the standard in `spec/` is not code. To propose a change to it, follow `CONTRIBUTING.md`.

## Supported versions

Fixes go into the latest release. Use the latest release of the checker and the Action.
