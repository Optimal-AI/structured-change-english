# Contributing

SCE changes through public proposals, so everyone who follows the standard can see why a rule exists.

## Proposing a change to the standard

Open an issue with the **Rule proposal** form. It asks for:

1. **The problem.** A real description that the current rules handle badly. Link the pull request when you can.
2. **The rule you propose**, written as it would appear in `spec/`.
3. **The kind of change:**
   - a **clarification** or a **new rule** that keeps every conforming description conforming. This goes in the next minor version.
   - a change that makes some conforming descriptions stop conforming. This waits for the next major version.

Rules should be measurable where possible. A rule a tool can check belongs in the checker and in the conformance table (section 7 of the spec).

## Changing the checker or the action

- Keep the checker free of dependencies, so it runs anywhere Python 3.10 runs.
- Add a test in `tests/` for every rule you add or change.
- Write the pull request description in SCE. The SCE check on each pull request runs the Action on it.
- The skill in `skills/structured-change-english/` carries copies of `spec/1.1.md`, the checker and the license files. When you change one of them, copy it there too. A test fails until the copies match.
- Every file in `examples/` must pass the checker, and every file in `examples/commits/` must pass `sce-check --commit`. CI runs `python3 -m unittest discover tests`, which checks them.

## Writing style

The standard follows its own rules where they apply: short sentences, one idea per sentence, no filler words, and no em dashes.
