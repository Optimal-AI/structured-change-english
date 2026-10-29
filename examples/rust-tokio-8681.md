<!-- Source: https://github.com/tokio-rs/tokio/pull/8681 -->
# tokio-rs/tokio#8681

A new trait implementation, just over the tiny-change limit. Written for the pull request linked above; not the author's own description.

### Summary

Lets callers check whether a `tokio_util::either::Either` stream has terminated.

- **Adds:** `FusedStream` for `Either`, where `is_terminated` returns the answer of the active variant
- **Adds:** a test that `is_terminated` turns true once a `Left` or `Right` stream ends

<details>
<summary>Details for reviewers</summary>

**Core files:** `tokio-util/src/either.rs`

</details>
