# Auctor Python Finalization Plan

Goal: turn the current Python library into something an outside project can install, import as one object, and use without reading the source. The plan covers four areas: an `Auctor` runtime object, the deferred Carmen features, bugs and edge cases, and plain-English documentation.

Versioning: the current release is 0.4.5, which covers the library as described in section 1. The work in this plan (the `Auctor` object, locking, helpers, Phase C fixes, docs and release readiness) is what takes the package to 0.5.0, the finalized Python release. Releases between are 0.4.x patches for fixes and 0.5.0 is cut at the end of Phase E. Any later minor or patch updates are reserved for finalization before C++ development begins.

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

## 2. Phase A: the `Auctor` object

**Status: complete.** A1-A4 are implemented and covered by
`python/tests/Auctor/test_auctor_object.py` and the Auctor examples.

Purpose: one importable object that owns the shared infrastructure and hands out ready-wired components.

```python
from Auctor import Auctor

with Auctor(root="project", log_path="auctor.log") as auctor:
    text = auctor.cicero.read_text("config.json")
    auctor.ovid.write_text("out.txt", "hello")
    auctor.livy.info("done")
    print(auctor.history.last())
```

### A1. Design

**Complete:** `Auctor` is exported from the package root and owns a private
Runtime, Livy and `OperationHistory`. It lazily exposes Cicero, Ovid and
Herodotus, plus `livy`, `history`, `runtime`, `environment`, `scriptor`,
`stylus`, `last_failure` and `log_file`. Repeatable `start()`/`stop()` and
context-manager cleanup are implemented.

- New module `python/src/Auctor/auctor.py`, exported as `Auctor.Auctor`. The existing functions (`initialize_auctor` and the rest) stay and keep working.
- Constructor arguments (all optional): `root`, `log_path`, `name`, `environment_overrides`, `livy` (use an existing one instead of creating one), `history` (same idea), `enable_logging` (default `True`).
- Owns: one `Runtime` instance, one `Livy`, one `OperationHistory`.
- Exposes lazily created components: `cicero`, `ovid`, `herodotus`, each built with the shared root, history and Livy. Also `livy`, `history`, `runtime` and an `environment` snapshot accessor.
- Lifecycle: `start()` and `stop()` (both safe to repeat), plus `with` support. `stop()` shuts down the Livy that the object created and leaves an injected one alone.
- Scriptor and Stylus are stateless modules. The object does not wrap them. It exposes them as read-only attributes (`auctor.scriptor`, `auctor.stylus`) only if that makes the import story simpler. Decide during A1 and record the choice in `docs/Runtime.md`.
- Failure model: constructor and argument problems raise. Expected operational failures stay with the components (`None`, `False`, history, Livy).
- The object does not call `os.environ`, does not install logging handlers on the root logger, and does not register global state beyond what Livy already does.

### A2. Make components independent of the module-level Runtime

**Complete:** Cicero, Ovid, Herodotus, `OperationHistory` and TTY accept
optional environment snapshots. `Auctor` passes its own Runtime snapshots to
the components.

Carmen and `TTY` constructors currently call the global `get_auctor_environment`. A per-object `Runtime` would be ignored unless they can take their settings from it.

- Add an optional `environment` argument (a mapping snapshot, as returned by `Runtime.get_auctor_environment(namespace)`) to `Cicero`, `Ovid`, `Herodotus`/`OperationHistory` and `TTY`. When it is `None`, behavior is unchanged.
- `Auctor` passes its own `Runtime` snapshot into each component.
- Test: two `Auctor` objects with different overrides do not affect each other or the global Runtime.

### A3. Livy behavior inside `Auctor`

**Complete:** `start()` initializes Livy, initialization failures return
`False` and remain available through `get_last_failure()`; `enable_logging=False`
creates no file and emits no Livy output. Auctor examples run under `-W error`.

- Livy creates its log file on initialize. `Auctor.start()` initializes it, and failure to open the log is reported through `livy.get_last_failure()` and a clear `start()` result, not an exception.
- Confirm that no component emits the implicit-initialization `RuntimeWarning` when used through `Auctor`. Examples run under `-W error`.
- `enable_logging=False` runs without a log file and without Livy output.

### A4. Tests, examples, docs

**Complete:** lifecycle, injected infrastructure, object isolation, shared
history, exception cleanup, constructor failures and log-failure tests are
covered. Quickstart and shared-history examples are added, and Runtime,
Carmen, Architecture and both README files document the object.

- `python/tests/Auctor/test_auctor_object.py`: lifecycle, repeat start/stop, injected Livy and history, isolation between objects, shared timeline across all three components, `with` block cleanup on an exception.
- `examples/python/auctor/auctor_01_quickstart.py` and `auctor_02_shared_history.py`.
- Add the page to `docs/Runtime.md` (or a new `docs/AuctorObject.md` with a Doxygen `@page`), update `README.md`, `python/README.md` and `docs/Architecture.md`.
- Runtime lifecycle management of Carmen objects (carried over from the Carmen plan) is delivered by the `Auctor` object, which creates and owns Livy, history and the Carmen components. `Runtime` itself stays defaults-only. Then update the sentences that say Runtime does not yet initialize Livy, Herodotus, Cicero or Ovid in `docs/Runtime.md` (Current scope) and the "Not yet implemented" list in `docs/Carmen.md`.

Exit criteria: a new project can `pip install auctor-utils`, `from Auctor import Auctor`, and read, edit, write, log and inspect history in under ten lines without constructing anything else.

## 3. Phase B: deferred Carmen work

**Status: complete.** B1-B3 are implemented: advisory sidecar locking, Scriptor-wrapped
Cicero/Ovid helpers, atomic file copies, dedicated `NOT_EMPTY`, and the
`is_within` path predicate.

### B1. File locking

Problem: Ovid's edits and appends are read-modify-write with no lock, so two writers can lose an update. Herodotus `move` without `overwrite` is check-then-act.

Design:

- Add a `FileLock` class in `Carmen/Herodotus` with `acquire(timeout=None) -> bool`, `release()`, `locked` and context-manager support (`with lock:` gives a lock whose `acquired` flag says whether it worked).
- Advisory locks only, standard library only: `fcntl.flock` on POSIX and `msvcrt.locking` on Windows.
- Lock a sidecar file (`<name>.lock` next to the target), not the target. Ovid's atomic write replaces the target file, so a lock on the old file would be lost.
- Failure to acquire is an expected failure: new `OperationOutcome.LOCKED`. It is recorded in history and logged as a warning.
- Ovid settings: `LOCK` (default `False`) and `LOCK_TIMEOUT` (seconds, default `5.0`), plus matching constructor arguments. When on, `replace_text`, `insert_text`, `append_*` and `truncate` take the lock around the whole read-modify-write.
- Herodotus: an optional `lock` setting that guards `move` without `overwrite`.
- Document: advisory only (a process that ignores the lock is not stopped), unreliable on some network filesystems, and the sidecar file is left in place after use (decide whether to remove it on release; default is to keep it, because removing it races with other waiters).

Tests: multi-process lost-update test (N processes each append or replace under a lock; the final content has every change), timeout returns `False` with `LOCKED`, lock released after an exception, Windows branch guarded.

### B2. Scriptor-wrapped helpers for Cicero and Ovid

Problem: the common flow (read, parse, edit, serialize, write) is repeated by every caller. The helpers should be thin, add no new parsing rules, and keep the existing failure model.

Cicero:

| Method | Returns |
|---|---|
| `read_json(path, strict=False, ...)` | parsed value, or `None` |
| `read_json_lines(path, ...)` | list of values, or `None` |
| `read_yaml(path, ...)` | parsed value, or `None` (needs the `yaml` extra) |
| `read_xml(path, ...)` | dict, or `None` |
| `read_config_value(path, key, section=None, default=None, format_hint=None)` | value, or `default` |

Ovid:

| Method | Returns |
|---|---|
| `write_json(path, value, indent=2, sort_keys=False, ...)` | `True` / `False` |
| `write_json_lines(path, values, ...)` | `True` / `False` |
| `write_yaml(path, value, ...)` / `write_xml(path, value, ...)` | `True` / `False` |
| `set_config_value(path, key, value, section=None, format_hint=None)` | `True` / `False` |
| `add_config_entry(...)` / `remove_config_entry(...)` | `True` / `False` |

Rules:

- A read or write failure behaves exactly as it does now. A parse or serialize failure is also an expected failure. Add `OperationOutcome.INVALID_CONTENT` for it, with the Scriptor error text in the history record and the Livy message.
- Config edits use `Scriptor.Config` on the file text, so unrelated text, comments and line endings survive, then go through the same atomic write as `replace_text`. A missing key on `set_config_value` is `False` with `NO_MATCH`.
- `read_json` returning `None` is ambiguous, because a valid JSON document can be `null`. Decision needed. Recommended: keep `None` for failure, document that `history.last().succeeded` tells the two apart, and add a `default` argument for callers who want a different failure value.
- These are methods on the existing classes. Scriptor stays free of file access, and Carmen only imports Scriptor inside the wrapper methods.
- Tests: success, read failure, parse failure, serialize failure (for example a non-serializable value), history and Livy for each, and a round trip that proves unrelated text is preserved.
- Examples: extend `cicero_03_with_scriptor.py` and `ovid_03_config_roundtrip.py` to use the helpers, and keep a short "do it by hand" version so the underlying composition stays visible.

### B3. Smaller Carmen limitations that are already documented

| Item | Action |
|---|---|
| `copy` with `overwrite` writes in place and can leave a partial file | Copy to a temp file in the destination directory, then `os.replace`, as Ovid does. Keep the existing behavior for directories. |
| Recursive `copy` has no rollback | Decide: document as final, or copy into a temp directory and rename. Prefer documenting unless a real caller needs it. |
| Non-empty `remove_dir` is `OTHER_ERROR` | Add `OperationOutcome.NOT_EMPTY`. |
| Cross-device `move` is copy then delete | Document as final. Reduce the window by copying atomically (above) before deleting. |
| Invalid arguments are not recorded in history | Document as final. They are programming errors and raise. |
| Whole-file reads only | Document as final. `max_bytes` bounds memory. A streaming reader is not part of finalization. |
| No way to ask whether a path stays inside `root` | Optional: add a read-only `Herodotus.is_within(root, path)` predicate (resolved paths, no sandboxing). Skip if no caller needs it. |
| Carmen tests ran on Linux with Python 3.14 only | Covered by Phase E. Re-check the POSIX-only permission and symlink tests, and Ovid's hard-link `overwrite=False` path, on Windows and macOS. |

## 4. Phase C: bugs and edge cases found in the current code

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
| C7 | Runtime | `shutdown_auctor()` clears overrides, but components keep the settings they captured at construction. This is documented for `TTY` and history but easy to miss. | **Done:** Kept captured snapshots and documented this behavior in the Runtime page. The `Auctor` object documentation will restate it when the object API is finalized. |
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

## 5. Phase D: plain-English documentation

**Status: in progress.** D1 entry points and D2 task guides are complete.
D3 is complete: `docs/Semantics.md` now has a central failure-values table,
and `docs/Glossary.md` defines the shared project terms. The six guides are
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

The reference pages are accurate but written for someone who already knows the design. The aim is that a new user can succeed from the README alone.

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

## 6. Phase E: release readiness

| Item | Action |
|---|---|
| Test automation | Add a workflow that runs the full suite and examples on every push and pull request, not only on tags. |
| Platforms and versions | Matrix: Ubuntu, Windows and macOS, with Python 3.10, 3.12 and 3.14 at minimum. Local Python 3.14 runs passed on Windows and Ubuntu under WSL (see C10); macOS and the full CI matrix remain unverified. Fix what fails and update platform caveats once green. |
| Type information | Add `py.typed` to the package and include it in package data. Add a type-checker run to CI and fix the findings in Carmen, Runtime and Livy first. |
| Lint and format | Add one formatter and linter configuration and run it in CI. |
| Optional dependency | Test with and without PyYAML. Confirm the `yaml` extra message is clear and that the base import never needs it. |
| Package check | Build the sdist and wheel, install into a clean environment, import `Auctor`, and run the quickstart example. |
| Versioning | Bump `__version__` and the Doxyfile `PROJECT_NUMBER` from 0.4.5 to 0.5.0. Move the `[Unreleased]` entries in `CHANGELOG.md` under 0.5.0, covering the `Auctor` object, locking, helpers, and any behavior change from Phase C. Keep each phase's changelog entry up to date as it lands. |
| Hooks | Confirm the pre-commit hooks in `scripts/hooks/` still match the final layout. |

## 7. Suggested order

1. **Phase C first pass.** Cheap, and it settles behavior that later work builds on (C1, C3, C4, C6 decisions).
2. **Phase A (complete).** The `Auctor` object and per-object settings (A2) are implemented before the helpers and locking add more arguments.
3. **Phase B1.** File locking, then B3 (`copy` and `NOT_EMPTY`), since both add outcomes.
4. **Phase B2.** Scriptor helpers on top of the final outcome list.
5. **Phase D.** Write docs once the API is settled, but draft D1 alongside Phase A so the quickstart is tested early.
6. **Phase E.** CI matrix can start any time. Do the final package check and version bump last.

Add each new `OperationOutcome` member (`LOCKED`, `INVALID_CONTENT`, `NOT_EMPTY`, and optionally `NAME_TOO_LONG`) together with a test that produces it, and update `docs/Herodotus.md` in the same change.

## 8. Definition of done

- Version is 0.5.0 in `Auctor.__version__` and the Doxyfile, `CHANGELOG.md` has a 0.5.0 section, and the tag `v0.5.0` is created.
- `from Auctor import Auctor` works and covers the quickstart without extra wiring.
- Locking, the Cicero and Ovid Scriptor helpers, and the Phase C fixes are implemented and tested.
- Full test suite and every example pass on Linux, Windows and macOS for the supported Python versions, in CI.
- The package builds, installs in a clean environment, and ships type information.
- Documentation passes the Doxygen run with no warnings, and a first-time reader can complete the README quickstart.
- No page describes a Python feature as planned unless it says plainly that it is outside this library.

Out of scope for this plan: the C++ implementation, streaming reads of very large files, directory watching, encoding detection, history persistence, and any sandboxing or authorization in `root`.
