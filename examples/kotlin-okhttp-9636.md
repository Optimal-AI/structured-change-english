<!-- Source: https://github.com/square/okhttp/pull/9636 -->
# square/okhttp#9636

A large change to test infrastructure. Written for the pull request linked above; not the author's own description.

### Summary

Lets OkHttp tests run the client and `MockWebServer` over an in-memory network, without TCP sockets.

- **Adds:** `FakeNetwork`, an in-memory network with fake socket and server socket factories
- **Changes:** `MockWebServer` to flush the response body to the socket before trailers
- **Moves:** `DelegatingSSLSocket` and the other delegating socket helpers into package `okhttp3.sockets`

<details>
<summary>Details for reviewers</summary>

**Core files:** `okhttp-testing-support/src/main/kotlin/okhttp3/sockets/FakeNetwork.kt`, `okhttp-testing-support/src/main/kotlin/okhttp3/sockets/FakeSocket.kt`, `okhttp-testing-support/src/main/kotlin/okhttp3/sockets/FakeServerSocket.kt`

**More changes**
- **Changes:** `Lockable.wait`, `notify`, `notifyAll` and `awaitNanos` from internal to public under `@OkHttpInternalApi` (`Lockable.kt`)
- **Adds:** a happy-path test that sends one GET through `FakeNetwork` to `MockWebServer` (`FakeNetworkOkHttpTest.kt`)
- **Changes:** `FakeSslSocket` to take its protocols and cipher suites as constructor lists (`CipherSuiteTest.kt`)

**Unchanged**
- OkHttp client behavior: the only change to `okhttp` main code is the visibility of `Lockable` helpers.

</details>
