# Results: October 2026

Two open-source models ran locally on a Mac mini (Apple M4, 24 GB) through Ollama: Qwen3 8B and Gemma 4 12B, with thinking off and temperature 0. Each wrote a free-form and an SCE description for the same 64 merged pull requests from 22 popular repositories, in Rust, Python, Go, TypeScript, Java, Kotlin, C++ and Ruby. The median pull request changes 62 lines.

Model spend was zero. A pull request took about a minute to describe both ways, including repairs.

## Length

| | Free-form, whole | SCE, above the fold | SCE, whole |
|---|---|---|---|
| Qwen3 8B | 170 words | 48 words | 85 words |
| Gemma 4 12B | 180 words | 49 words | 86 words |

A reader of an SCE description reads about 72% fewer words before deciding whether to open the details, and the whole description is half as long.

## Code names

| | Free-form | SCE first draft | SCE after the checker |
|---|---|---|---|
| Gemma 4 12B: a name not written as in the code | 28.1% | 15.6% | 3.1% |
| Qwen3 8B: a name not written as in the code | 10.9% | 15.6% | 14.1% |
| Both: an invented name, checked by hand | 2 of 128 | 0 of 128 | 0 of 128 |

- A name **not written as in the code** is real but in a different form, usually a qualified name the model built, such as `SourceId::stable_hash` when the code only has `stable_hash`. Rule 3.1 forbids these because an agent that searches for the name will not find it.
- With Gemma, SCE and its checker cut these from 28% of descriptions to 3%. Qwen keeps building qualified names and does not fix them when the checker reports them, so SCE does not help it here.
- Invented names were rare in both formats. The two in free-form descriptions were a Java method that does not exist (`Matcher.appendBytes()`) and a directory the change does not have (`deps_extra`). No SCE description had one. The scorer also flagged `true` in one SCE description and `NumberToHumanConverter`-style class names in a few; by hand, these are real (Python's `True`, and classes named after files in the diff). These counts are too small to claim a difference.

## Conformance

| | SCE first draft | After 2 checker rounds | After `--fix` and 2 checker rounds |
|---|---|---|---|
| Qwen3 8B | 3.1% | 23.4% | 59.4% |
| Gemma 4 12B | 4.7% | not run | 62.5% |

- Small models rarely write a conforming description on the first try. Qwen most often writes out empty sections, such as `**Exported API changed:** None`. Gemma most often starts item text with a verb of its own, puts more than 3 items above the fold, and writes out empty sections.
- The checker's `--fix` step makes the corrections that need no judgement. With it, about 60% of descriptions conform after two repair rounds, with either model.
- What still fails: for Gemma, item text that starts with its own verb ("**Changes:** updates documentation") and more than 3 items above the fold; for Qwen, items over 15 words and built qualified names.

## Reliability

Gemma 4 12B once repeated itself without stopping. A cap of 1,500 output tokens per reply now ends a run like that, and no other pull request needed it.

## What this shows

- SCE descriptions are much shorter than free-form ones from the same model and the same input.
- The cheapest models can write SCE when code does the mechanical work. About 60% conform fully; the rest break a length or wording rule more often than a factual one.
- With these pull requests, small models rarely make up code names in either format, so we do not claim that SCE prevents invented names.

## Limits

- 64 pull requests, chosen by date, not at random, with diffs under 20,000 characters.
- Every pull request here has an author's description, often a detailed one. Models given an empty description may behave differently.
- Code names outside backticks are found by their shape, so some are missed.
- Conformance measures the rules a tool can check. It does not measure whether each statement is true; that needs a reader.
