<!-- Source: https://github.com/fmtlib/fmt/pull/4885 -->
# fmtlib/fmt#4885

A medium feature with build and CI changes. Written for the pull request linked above; not the author's own description.

### Summary

Formats enums annotated with `fmt::as_identifiers` as their enumerator identifiers, using C++26 reflection.

- **Adds:** `fmt/enum.h`, a formatter for annotated enums that accepts string format specs.
- **Adds:** when a value matches no enumerator, the formatter writes its underlying value in decimal.
- **Adds:** the `FMT_USE_REFLECTION` macro, set from compiler support and overridable by the user.

<details>
<summary>Details for reviewers</summary>

**Core files:** `include/fmt/enum.h`, `CMakeLists.txt`

**More changes**
- **Adds:** when `fmt-module` is built with C++26, CMake detects reflection and adds `-freflection` if GCC needs it (`CMakeLists.txt`)
- **Adds:** `fmt/enum.h` to the module, so importers get it only when the module has reflection (`src/fmt.cc`)
- **Changes:** `format-test` to build with `-Wno-sfinae-incomplete` on GCC 16 and later (`test/CMakeLists.txt`)
- **Adds:** `enum-test`, built only when the compiler supports reflection (`test/CMakeLists.txt`, `test/enum-test.cc`)
- **Adds:** a GCC 16, C++26 job to Linux CI (`.github/workflows/linux.yml`)
- **Adds:** an Enum Formatting section to the API docs (`doc/api.md`)

**Unchanged**
- Enums without the `fmt::as_identifiers` annotation format as before.
- When reflection is unavailable, `fmt/enum.h` is empty.

</details>
