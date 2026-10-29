<!-- Source: https://github.com/gohugoio/hugo/pull/15471 -->
# gohugoio/hugo#15471

A security fix with an exported API change and an Unchanged section. Written for the pull request linked above; not the author's own description.

### Summary

Escapes HTML in front matter menu `pre` and `post`, because front matter is untrusted content.

- **Fixes:** front matter menu `pre` and `post` rendering as HTML unless `security.allowContent` allows `text/html`
- **Adds:** a `warning-menu-pre-post-html-escaped` warning when an escaped value contained HTML markup
- **Adds:** tests for escaping with default settings and with HTML content allowed

**Exported API changed:** `PageMenusFromPage` (declaration changed)

<details>
<summary>Details for reviewers</summary>

**Core files:** `navigation/pagemenus.go`, `hugolib/page__menus.go`

**More changes**
- **Adds:** a docs note that front matter `pre` and `post` are HTML escaped by default (`docs/content/en/_common/menu-entries/pre-and-post.md`)

**Unchanged**
- Menu entries defined in the project configuration still render `pre` and `post` as HTML.
- When `security.allowContent` allows `text/html`, front matter `pre` and `post` still render as HTML.

</details>
