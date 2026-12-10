# Structured Change English (SCE) 1.1

A format and a set of writing rules for describing a code change. The reader can be a person, a coding agent, or both. Typical uses are a pull request description, a commit message, the report a coding agent gives after it changes code, and a hand-off between agents.

Created by Syed Ahmed. Maintained by [Optimal AI](https://getoptimal.ai).

## Why SCE

ASD-STE100 Simplified Technical English is written for instructions, such as maintenance procedures. A description of a code change holds different content: what changed, what stayed the same, why, and what could break.

SCE borrows from existing standards and adds what they lack:

| Source | What SCE takes from it |
|---|---|
| [ASD-STE100](https://www.asd-ste100.org/) | Measurable writing rules: sentence length, one idea per sentence, short noun groups, one term per concept. Not its dictionary. |
| [ISO 24495-1 Plain language](https://www.iso.org/standard/78907.html) | The goal: the reader can find, understand and use what they need. |
| [Diátaxis](https://diataxis.fr/) | One kind of content per section. |
| [EARS](https://alistairmavin.com/ears/) | Sentence patterns for behavior that depends on a condition. |
| [Keep a Changelog](https://keepachangelog.com/), [Conventional Commits](https://www.conventionalcommits.org/) | A fixed set of change verbs. |

STE works because of its approved dictionary. A general dictionary does not carry over to software, because every codebase has its own nouns. **In SCE, the code is the dictionary**: the names of functions, types, files and settings in the change. SCE adds a small dictionary of its own for the one thing every change shares: the kind of change (section 4).

## How to read this standard

Rules are numbered by section, such as Rule 3.5, so a reviewer or a tool can cite them. "Must" is a rule a tool can check. "Should" needs judgement.

## 1. Structure

An SCE description has two parts.

**Above the fold**, for people:

- **Rule 1.1 Headline.** One sentence that says what the change does for its users or for the system. Take the purpose from the author's stated reason, and say it in terms of the result.
- **Rule 1.2 Top changes.** Up to 3 change items, most important first. Use fewer when the change has fewer; never pad.
- **Rule 1.3 Flags.** One line each, only when they apply, for facts a reader must not miss:
  - a database migration, named by its file name without the folder;
  - a changed dependency manifest;
  - a new environment variable the code reads;
  - an exported API that already existed and is now removed, renamed, moved, or has a changed declaration (signature, type, or narrower visibility).

  Each flag line names at most 4 items and counts the rest ("and 3 more"). New exported API is not a flag: it is an **Adds** item. Code in a module that is not published, such as test support, is not exported API.

**Below the fold**, in a collapsed section, for reviewers and agents:

- **Rule 1.4 Risks.** Concrete problems you can confirm in the code you can see. Usually empty. Do not list a risk that depends on how a library you cannot read behaves. Risks come first, because someone who opens the details is looking for problems.
- **Rule 1.5 Core files.** Where the main logic of the change lives. A fact, not a task. Tests and docs are core files only when the change has nothing else.
- **Rule 1.6 More changes.** Change items 4 and up, so this section exists only when 3 items are above the fold. Each item may name up to 3 files.
- **Rule 1.7 Unchanged.** Behavior that a reader would expect this change to affect, and that stays the same. A limit of a new feature is not unchanged behavior: say it in the item it limits.

- **Rule 1.8** An SCE description does not tell the reviewer what to do. It contains no review steps and no generic advice.
- **Rule 1.9** A description that is read after later commits must not hold facts those commits make wrong in a misleading way, such as a list of every changed function. The code host already shows that list.

| Section | Kind of content | Written from |
|---|---|---|
| Headline | explanation | the author's stated reason |
| Changes, Unchanged | reference | the change |
| Flags | reference | the diff, ideally by a tool |
| Risks | explanation | the code, only when concrete |

## 2. Length

People skim. Length follows the size of the change, not a setting.

| Rule | Limit |
|---|---|
| 2.1 Words above the fold | about 60, at most 70 |
| 2.2 Headline | 1 sentence, at most 15 words |
| 2.3 Change item, counting its verb | at most 15 words for the 3 above the fold, 20 for the rest |
| 2.4 Any sentence | at most 25 words |
| 2.5 Tiny change (at most 2 files and 30 changed lines, counting added and deleted lines in every file, tests included) | headline and flags only, nothing below the fold |
| 2.6 Empty section | left out. Never write "None identified." |

- **Rule 2.7** Do not repeat what the code host already shows, such as the file list or line counts.

## 3. Writing rules

- **Rule 3.1 Use the code's names, in backticks.** `set_mode()`, `RetryPolicy`, `src/app.ts`. Every backticked name must appear, as written, in the change or in the author's description. Do not build qualified names such as `Client.connect` unless that text appears; write `connect()` instead.
- **Rule 3.2 One term per concept.** If you call something a "mode change", do not also call it a "mode update".
- **Rule 3.3 One idea per sentence.** Active voice, present tense.
- **Rule 3.4 At most 3 nouns in a row.** "container mode update retry logic" is not allowed.
- **Rule 3.5 Label each change item with a change verb** from section 4. The verb is a bold label with a colon, and the text continues it in lower case, so label and text read as one sentence: "**Adds:** retry with backoff", "**Changes:** `retry()` to wait 2 seconds", "**Fixes:** when the cache is empty, `load()` no longer throws". The text must not start with a verb of its own. "**Adds:** Processes delayed payments" makes the reader re-read, and two verbs can disagree.
- **Rule 3.6 The label and its text make one true statement.** Code that now keeps a value it used to overwrite is "**Fixes:** retries that overwrite the first start time", not "**Changes:** the first start time", which says the opposite.
- **Rule 3.7 Describe behavior, not edits.** "Adds retry with backoff when a container rejects a mode change", not "Edits `zmq_manager.py`". An item that only changes documentation names the document.
- **Rule 3.8 Write conditional behavior as EARS:** "When <condition>, <thing> <does something>." In a change item the clause follows the label: "**Fixes:** when fulfillment fails, the webhook returns an error so the payment provider retries."
- **Rule 3.9 Label guesses.** If the author gave no reason for the change at all, end the headline with "_(Inferred from code.)_". When the author gave a reason, do not add the label, even if the details come from the code.
- **Rule 3.10 No filler words.** See section 4.3.
- **Rule 3.11 Plain text only.** No em dashes, no emoji, no HTML, no links. Inline code in backticks is the only markup inside a field.
- **Rule 3.12 State each fact once.**

## 4. Dictionary

### 4.1 Change verbs

Every change item starts with exactly one of these seven verbs.

| Verb | Use it when | Example |
|---|---|---|
| **Adds** | something exists that did not before: behavior, API, file, setting | **Adds:** a `--dry-run` flag to `deploy`. |
| **Changes** | something that existed now works differently, and it was not wrong before. A change made to support a new feature is a Change. | **Changes:** `retry()` to wait 2 seconds before the first retry. |
| **Removes** | something no longer exists | **Removes:** the unused `legacyAuth` module. |
| **Renames** | the same thing has a new name | **Renames:** `getUser` to `findUser`. |
| **Moves** | the same thing is in a new place | **Moves:** `parseDate` from `utils.ts` to `dates.ts`. |
| **Fixes** | something was wrong and now is right, including stopping something unwanted. If the fix has an exception, put it in the item ("unless ..."). | **Fixes:** when the cache is empty, `load()` no longer throws. |
| **Deprecates** | something still works but is marked for removal | **Deprecates:** the `v1` endpoints in favor of `v2`. |

### 4.2 Verbs that map to the dictionary

A tool may correct these to the dictionary verb. A writer should use the dictionary verb.

| Written | Use instead |
|---|---|
| Introduces, Creates | Adds |
| Updates, Modifies | Changes |
| Deletes, Drops | Removes |

### 4.3 Filler words

These words claim quality instead of describing behavior. Do not use them:

robust, seamless, seamlessly, comprehensive, leverage, leverages, enhance, enhances, ensure, ensures, streamline, streamlines.

## 5. Template

```markdown
### Summary

<Headline: one sentence, at most 15 words.>

- **<Verb>:** <text, at most 15 words with the verb>
- **<Verb>:** <text>
- **<Verb>:** <text>

**Database migration:** `<file>`
**Dependencies changed:** `<manifest>`
**New environment variables read:** `<NAME>`
**Exported API changed:** `<name>` (<removed | declaration changed | moved from `<old place>` | renamed from `<old name>`>)

<details>
<summary>Details for reviewers</summary>

**Risks**
- <concrete problem>

**Core files:** `<path>`, `<path>`

**More changes**
- **<Verb>:** <text, at most 20 words> (`<file>`)

**Unchanged**
- <behavior that stays the same>

</details>
```

Leave out every line and section that does not apply (Rule 2.6). A tiny change keeps only the headline and flags (Rule 2.5).

## 6. Example

Before, a typical generated summary: about 150 words above the fold, with the same five facts repeated in four sections.

> Adds resilient cross-container mode propagation by retrying containers that are unavailable during the initial fan-out. Mode updates now use bounded gRPC timeouts, capped reconnect backoff, serialized requests, and generation tracking so newer modes supersede stale retries...

After, in SCE:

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

## 7. Conformance

A description conforms to SCE 1.1 when it passes every "must" rule a tool can check:

| Check | Rule |
|---|---|
| A headline exists and is one sentence of at most 15 words | 1.1, 2.2 |
| At most 3 change items above the fold | 1.2 |
| "More changes" only when 3 items are above the fold | 1.6 |
| Every change item starts with a dictionary verb as a bold label with a colon | 3.5, 4.1 |
| Change item text does not start with a verb of its own | 3.5 |
| Change item length, counting the verb | 2.3 |
| Words above the fold, and sentence length | 2.1, 2.4 |
| No section reads "None" or similar | 2.6 |
| Every backticked name appears in the change or the author's description | 3.1 |
| No filler words | 3.10, 4.3 |
| No em dashes, emoji, HTML (other than the details block) or links in a field | 3.11 |
| No change item repeated | 3.12 |

Rules 1.4, 1.7, 3.2, 3.3, 3.4, 3.6, 3.7 and 3.8 need judgement and are not checked by a tool. A writer, person or agent, should check them on every description.

A tool that writes SCE from text a pull request author controls should also strip HTML comments, links and `@mentions` from what it posts, so the author's text cannot hide markers or notify people through the description.

A commit message has its own layout and conformance table in section 8.

## 8. Commit messages

A commit message describes a change, so SCE applies to it. Git and the tools around it expect plain text in a fixed layout, so a commit message holds the same parts in a different shape.

```text
<Subject: what the commit does, as a command>

<Reason: why the change was made. Optional.>

- <Verb>: <text, at most 15 words with the verb>
- <Verb>: <text>
- <Verb>: <text>

Database-Migration: <file>
Dependencies-Changed: <manifest>
New-Env-Var: <NAME>
API-Changed: <name> (<removed | declaration changed | moved from <old place> | renamed from <old name>>)
```

Leave out every part that does not apply (Rule 2.6).

- **Rule 8.1 Subject line.** The first line is the headline (Rule 1.1), written as a command: "Retry containers that miss a mode change", not "Retries containers that miss a mode change". Git writes its own subjects this way, such as "Revert" and "Merge", and most histories follow it. The subject must be one sentence of at most 15 words and 72 characters, with no period at the end. It must not start with a third-person or past form such as "Adds" or "Fixed".
- **Rule 8.2 Blank line.** The second line must be empty. Body lines should be at most 72 characters, except URLs in trailers.
- **Rule 8.3 Reason.** An optional paragraph after the subject says why the change was made. Take it from the author's stated reason. If no reason is known, leave the paragraph out and do not guess, so a commit never carries "(Inferred from code.)" (Rule 3.9). The reason must come before the change items, and should be at most 3 sentences.
- **Rule 8.4 Change items.** Each item is one list line: "- ", the verb, a colon and the text, as in "- Adds: retry with backoff". The verb is not bold. A longer item continues on lines indented by 2 spaces. Rules 1.2, 2.3, 3.5 to 3.8, 3.12 and 4.1 apply. A commit has no fold, so items 4 and up follow the first 3 in the same list, at most 20 words each.
  The list marker is required. Git reads `Key: value` lines in the last paragraph as trailers. Without the marker, `git commit -s` would add its `Signed-off-by` line to the change items.
- **Rule 8.5 Flags as trailers.** Flags (Rule 1.3) go in the trailer block at the end of the message, with other trailers such as `Co-authored-by`. Each trailer names one item; repeat the key for more items. Values must not use backticks, so tools can read them. For example, `git log --format='%(trailers:key=API-Changed,valueonly)'` lists every exported API change in a history.

  | Flag | Trailer key |
  |---|---|
  | Database migration | `Database-Migration` |
  | Dependencies changed | `Dependencies-Changed` |
  | New environment variable read | `New-Env-Var` |
  | Exported API changed | `API-Changed` |

- **Rule 8.6 Plain text.** A commit message must not hold Markdown other than inline code in backticks: no bold, no headings, no details block. Git deletes lines that start with `#` as comments, so a heading such as "### Summary" disappears. Rule 3.11 applies, except that trailers may hold URLs.
- **Rule 8.7 Tiny change.** A tiny change (Rule 2.5) has a subject and trailers only, and no change items. It may have a reason, because the reason is what a later reader of the history needs most.
- **Rule 8.8 Rules that do not apply.** A commit has no fold, so Rules 1.4 to 1.7 and 2.1 do not apply. Rule 1.9 does not apply either, because a commit describes one fixed state of the code.
- **Rule 8.9 Messages git writes.** Merge commits, reverts, and `fixup!`, `squash!` and `amend!` commits are not checked.

### 8.10 From a pull request

When a pull request is squashed into one commit, its description becomes the commit message:

| Pull request description | Commit message |
|---|---|
| Headline | subject, as a command |
| Top changes, More changes | change items, in the same order |
| Flags | trailers |
| Risks, Core files, Unchanged | left out |

### 8.11 Example

The example from section 6, as a commit message:

```text
Retry containers that miss a mode change

- Adds: retry with backoff when a container rejects a mode change.
- Adds: cancellation of older retries when a newer mode change arrives.
- Changes: `set_mode()` to accept a `timeout`.
```

### 8.12 Conformance

A commit message conforms to SCE 1.1 when it passes every check below:

| Check | Rule |
|---|---|
| A subject exists and is one sentence of at most 15 words and 72 characters | 8.1, 2.2 |
| The subject has no period at the end and does not start with a third-person or past form of a change verb | 8.1 |
| The second line is empty | 8.2 |
| The reason comes before the change items | 8.3 |
| Every list line is a change item that starts with a dictionary verb and a colon | 8.4, 3.5, 4.1 |
| Change item text does not start with a verb of its own | 3.5 |
| Change item length, counting the verb | 2.3 |
| Sentence length | 2.4 |
| No trailer reads "None" or similar | 2.6 |
| Trailer values hold no backticks | 8.5 |
| Every backticked name appears in the change or the author's description | 3.1 |
| A tiny change has no change items | 8.7, 2.5 |
| No filler words | 3.10, 4.3 |
| No Markdown other than backticks; no em dashes, emoji, HTML, or links outside trailers | 8.6, 3.11 |
| No change item repeated | 3.12 |

## 9. Versions

SCE uses semantic versioning. A new major version may change rules; a minor version only adds rules or clarifies them. This document is SCE 1.1. See `CHANGELOG.md` for what changed between versions.

## 10. License

This standard is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Structured Change English by Syed Ahmed, maintained by Optimal AI".
