# Auctor Python Finalization Plan

Goal: turn the current Python library into something an outside project can install, import as one object, and use without reading the source. The remaining work covers bugs and edge cases, plain-English documentation, and release readiness.

Versioning: the current release is 0.4.5. The completed `Auctor` object, Carmen locking and helpers, and remaining work in this plan (Phase C fixes, docs and release readiness) are what take the package to 0.5.0, the finalized Python release. Releases between are 0.4.x patches for fixes and 0.5.0 is cut at the end of Phase E. Any later minor or patch updates are reserved for finalization before C++ development begins.

## 1. What exists today

Verified on Windows with Python 3.11: 1113 tests pass and all examples run.

| Area | What is there |
|---|---|
| Top-level `Auctor` | Exports `Auctor`, `__version__`, `EnvironmentDefaults`, Livy diagnostics, and Carmen history types. The ready-wired `Auctor` object owns one Runtime, Livy and OperationHistory. |
| Runtime | A `Runtime` class plus one module-level instance. It gathers package defaults (Stylus.TTY and the three Carmen components) and keeps in-memory overrides. It does not create or own Livy, Carmen or Stylus objects. |
| Livy | Instance-based logging with categories and last-failure tracking. A caller creates and initializes it. |
| Carmen | `Herodotus` (discovery, mutation, history), `Cicero` (reads), `Ovid` (atomic writes and edits). Each takes `root`, `history` and `livy` separately. |
| Scriptor | In-memory JSON, JSON Lines, JSON pointer and patch helpers, YAML (needs PyYAML), XML, `Config` get/set/add/remove for JSON, INI and ENV text, format detection, fenced-block conversion, and `LineReader`. Lua, Python and C++ are recognition only (`looks_like`). |
| Stylus | Colors, TTY detection, prompts, spinners. |
| Packaging | `auctor-utils`, Python 3.10 or newer, no required dependencies, optional `yaml` extra. The publish workflow runs on tags and manual dispatch only, on Ubuntu with Python 3.10. There is no `py.typed` marker and no lint or type-check configuration. |

How the pieces are used together today: callers may use the ready-wired
`Auctor` object or continue composing `Livy`, `OperationHistory`, and Carmen
classes explicitly. Scriptor remains an independent in-memory utility.

## 2. Phase C: bugs and edge cases found in the current code

Each item needs a test that fails first, then a fix or an explicit documented decision.

**Status:** C1-C9 are complete. C10 has Windows and Linux test results; macOS and the full version matrix remain for Phase E.

| # | Where | Finding | Proposed fix |
|---|---|---|---|
| C1 | `Herodotus.find` | An absolute pattern such as `/tmp/*` raised `NotImplementedError`. | **Done:** Reject a non-relative pattern up front with `ValueError`; added a regression assertion and documented the behavior. |
| C2 | `Herodotus.find` | A pattern starting with `..` returns paths outside the base directory. Consistent with "root is context, not a sandbox", but surprising. | **Done:** Documented that `..` patterns can return matches outside both the search directory and `root`; no code change. |
| C3 | `Ovid.insert_text` | An offset between `\r` and `\n` of a CRLF pair split the line ending and produced `\r` + text + `\n`. | **Done:** Reject offsets inside a CRLF pair with `ValueError`; added a regression test that verifies the file remains unchanged. |
| C4 | `Cicero` reads | Reading a FIFO or device file can block forever. | **Done:** Added an `os.stat` plus `os.open`/`fstat` regular-file check; `WRONG_TYPE` is returned for FIFOs, devices and other non-regular files, with a POSIX FIFO regression test and documentation. |
| C5 | Any operation | A name that is too long for the filesystem is reported as `OTHER_ERROR`. | **Done:** Added `OperationOutcome.NAME_TOO_LONG` for `ENAMETOOLONG` and Windows filename-range errors, with classification and operation regression tests. |
| C6 | `Ovid.write_text` | A trailing slash in the path (`"dir/"`) writes a file named `dir`. | **Done:** Rejected `/` or `\` trailing separators with `ValueError` across all Ovid write, append and edit entry points; added regression tests and documented the rule. |
| C7 | Runtime | `shutdown_auctor()` clears overrides, but components keep the settings they captured at construction. This is documented for `TTY` and history but easy to miss. | **Done:** Kept captured snapshots and documented this behavior for Runtime and the `Auctor` object. |
| C8 | Livy | `shutdown_all` is registered with `atexit`. Confirm that an `Auctor` object that is never stopped does not leave an unflushed log or a held file on Windows. | **Done:** Added tests for explicit `shutdown_all()` flushing and for a subprocess exit with an unstopped Livy, and documented `atexit` cleanup as a fallback rather than lifecycle management. |
| C9 | Ovid atomic write | Existing file ownership, extended attributes and hard links are not preserved when the file is replaced. Permission bits are. | **Done:** Documented ownership, extended attribute and hard-link limitations, plus `atomic=False` as the in-place modification workaround. |
| C10 | Platforms | Tests need verification across platforms and Python versions. | **In progress:** The full suite passed on Windows with Python 3.14.7 (1,101 passed, 11 skipped), Ubuntu under WSL with Python 3.14.4 (1,112 passed), and the Phase A implementation on Windows with Python 3.11 (1,113 passed, 11 skipped). macOS and the full Phase E version matrix remain untested. |

Also run a short sweep before release, one test per item:

- Empty and whitespace-only inputs for every Scriptor `parse_*` and `Config` function.
- CRLF, CR-only and mixed line endings through `Config`, `LineReader`, `Cicero.open_lines` and `Ovid.write_lines`.
- Unicode: BOM files with `utf-8` and `utf-8-sig`, non-BMP characters, and a file with invalid bytes under `strict`, `replace` and `surrogateescape`.
- Paths: relative with `root`, absolute with `root`, `..`, symlink loops, dangling symlinks, spaces and non-ASCII names.
- Large inputs: a file just under and just over `max_bytes`, and a history at `MAX_HISTORY`.
- Concurrency: shared `OperationHistory` from several threads, and two `Auctor` objects at once.

## 3. Phase D: plain-English documentation

**Status: in progress.** D1 entry points and D2 task guides are complete.
D3 has a central failure-values table in `docs/Semantics.md` and a glossary in
`docs/Glossary.md`, but reference corrections remain. The six guides are
consolidated in `docs/Guides.md`, with example sources registered in
`docs/Examples.dox`. The Python README and package documentation are embedded
in their API groups, with redirects for former page URLs.

The Python API is organized into nested Doxygen groups for Auctor, Environment,
Carmen, Scriptor, Stylus, Livy and Runtime, including their component and
contract subgroups. Implementation files and public API members have Doxygen
markers; private non-constructor functions are not assigned to the API groups.
Local generation and cleanup use `tools/GenerateDocumentation.py` and
`tools/RemoveGeneratedDocumentation.py` with isolated, Git-ignored output in
`docs/generated/`; cleanup preserves templates and unmanaged or modified files.
The deployment workflow runs Doxygen directly, checks UTF-8, displays
diagnostics, and runs the documentation tests before publishing.

D4 verification remains in progress. A local Doxygen run generated HTML and
LaTeX, and all eight documentation tests passed, including group and guide-link
checks. Doxygen still reports warnings; PDF compilation and the updated
deployment workflow have not yet been verified in GitHub Actions.
Carmen references now cover the helpers, advisory locking, and cross-device
file-move behavior.

The reference pages still need the broader audit below and should be approachable
without prior knowledge of the design. The aim is that a new user can succeed
from the README alone.

### D1. Entry points

- Rewrite the root `README.md` and `python/README.md` opening: what Auctor is in two sentences, install, a ten-line `Auctor` example, then links.
- Add a "Which component do I use?" table keyed by task (read a file, change a setting, show progress, log a failure, parse JSON).
- Add a short "How failures work" section: a failed read gives `None`, a failed write gives `False`, a bad argument raises, and the reason is in `history` and Livy. One worked example with output.

### D2. Task-based guides

New short guides, each under one screen, each with a runnable example in `examples/python/`:

1. Read and write files safely.
2. Edit a config file without losing comments.
3. Find out why something failed (history and Livy).
4. Share one history and log across components.
5. Use file locking.
6. Use Auctor from a larger application (the `Auctor` object, settings, shutdown).

Keep them on the single Auctor Guides page, linked from the README, with each
section linking to its runnable example.

### D3. Reference clean-up

- Every public function and class has a docstring that says what it returns on success, what it returns on failure, and what it raises. Audit Carmen, Livy, Runtime and Stylus for gaps first, then Scriptor.
- Replace repeated explanations with one "Failure values" table in `docs/Semantics.md` and link to it.
- Add a glossary page for the project's own words: root, history, outcome, category, snapshot, expected failure, programming error.
- Where a page says "planned" or "not yet implemented", either the item is finished by this plan or the sentence says plainly that it will not be done in the Python library.
- Keep the Windows and Python-version caveats in one place until Phase E removes them.

### D4. Checks

- Run Doxygen and fix every warning.
- Every code block in the docs is covered by an example that runs in the example tests, or is marked as an excerpt.
- Have someone who has not seen the project follow the README and report where they got stuck.

## 4. Phase E: release readiness

| Item | Action |
|---|---|
| Test automation | Add a workflow that runs the full suite and examples on every push and pull request, not only on tags. |
| Platforms and versions | Matrix: Ubuntu, Windows and macOS, with Python 3.10, 3.12 and 3.14 at minimum. Local Python 3.14 runs passed on Windows and Ubuntu under WSL (see C10); macOS and the full CI matrix remain unverified. Re-check POSIX-only permission and symlink tests and Ovid's hard-link `overwrite=False` path. Fix what fails and update platform caveats once green. |
| Type information | Add `py.typed` to the package and include it in package data. Add a type-checker run to CI and fix the findings in Carmen, Runtime and Livy first. |
| Lint and format | Add one formatter and linter configuration and run it in CI. |
| Optional dependency | Test with and without PyYAML. Confirm the `yaml` extra message is clear and that the base import never needs it. |
| Package check | Build the sdist and wheel, install into a clean environment, import `Auctor`, and run the quickstart example. |
| Versioning | Bump `__version__` and the Doxyfile `PROJECT_NUMBER` from 0.4.5 to 0.5.0. Move the `[Unreleased]` entries in `CHANGELOG.md` under 0.5.0, covering the `Auctor` object, locking, helpers, and any behavior change from Phase C. Keep each phase's changelog entry up to date as it lands. |
| Hooks | Confirm the pre-commit hooks in `scripts/hooks/` still match the final layout. |

## 5. Suggested order

1. **Phase C.** Complete the release edge-case sweep and platform verification.
2. **Phase D.** Correct the remaining references and finish documentation checks.
3. **Phase E.** Establish the CI matrix, then finish the package check and version bump.

## 6. Definition of done

- Version is 0.5.0 in `Auctor.__version__` and the Doxyfile, `CHANGELOG.md` has a 0.5.0 section, and the tag `v0.5.0` is created.
- `from Auctor import Auctor` works and covers the quickstart without extra wiring.
- Locking, the Cicero and Ovid Scriptor helpers, and the Phase C fixes are implemented and tested.
- Full test suite and every example pass on Linux, Windows and macOS for the supported Python versions, in CI.
- The package builds, installs in a clean environment, and ships type information.
- Documentation passes the Doxygen run with no warnings, and a first-time reader can complete the README quickstart.
- No page describes a Python feature as planned unless it says plainly that it is outside this library.

Out of scope for this plan: the C++ implementation, streaming reads of very large files, directory watching, encoding detection, history persistence, and any sandboxing or authorization in `root`.
