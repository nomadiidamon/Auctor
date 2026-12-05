# Carmen Implementation Plan

Scope: the Python implementation of `Auctor.Carmen`, in this order: **Herodotus**, **Cicero**, **Ovid**. The C++ implementation is out of scope here, but every decision below follows the shared contract in `docs/Semantics.md` and `docs/Concepts.md` so C++ can mirror it later.

## 0. Progress

| Step | Status |
|---|---|
| Phase 1: Herodotus (code, tests, examples, tooling, docs) | **Done** |
| Scriptor `LineReader` | **Done** (`Auctor.Scriptor.Lines`) |
| Phase 2: Cicero (code, tests, examples, docs) | **Done** |
| Phase 3: Ovid (code, tests, examples, docs) | **Done** |
| Final doc sweep | **Done** |

Sections 1 to 8 below are the original plan and are kept as written, except where marked. Section 0 records what was actually built.

### Phase 1 result

- **Code** (`python/src/Auctor/Carmen/`): `_contract.py`, and `Herodotus/{history,_recording,environment,herodotus,__init__}.py`. `HerodotusEnvironmentDefaults` is registered in `Runtime._default_providers`.
- **Tests** (`python/tests/Carmen/Herodotus/`): 117 passing, in six files (history, herodotus, recording, livy, environment, examples).
- **Examples** (`examples/python/carmen/herodotus/`): `herodotus_01_discovery` to `herodotus_04_livy`, run with `-W error`, leaving no files behind.
- **Tooling**: `python/tools/Carmen/{run_tests,run_examples,clean}.py` and `python/scripts/Carmen/*.{sh,bat}`, registered in the aggregate `run_tests.py`, `run_all_examples.py` and `clean.py`. The aggregate shell and batch scripts under `python/scripts/` hold no per-module lists, so they needed no change.
- **Docs**: new `docs/Carmen.md`, `docs/Herodotus.md`, and `python/src/Auctor/Carmen/README.md`. Updated `README.md`, `docs/Architecture.md`, `docs/Semantics.md`, `docs/Runtime.md`, the Carmen package docstrings, and the aggregate tool docstrings. Every documentation page now has a Doxygen `@page` (or `@mainpage`) marker, `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` were added to the Doxygen `INPUT`, and links between pages use the GitHub Pages URLs (only the root `README.md` uses file links).
- **Baseline**: the full suite passes (923 tests).

### Phase 2 result

- **Code** (`python/src/Auctor/Carmen/Cicero/`): `cicero.py`, `environment.py`, `__init__.py`. `CiceroEnvironmentDefaults` (`ENCODING`, `ERRORS`) is registered in `Runtime._default_providers`.
- **API**: `read_text`, `read_bytes`, `read_chunk`, and `open_lines`. `Cicero` also takes `encoding` and `errors` in the constructor, which override the Runtime snapshot.
- **`open_lines`** (promoted from the deferred list): reads the whole file up front, then returns a Scriptor `LineReader` (`keepends=True` by default), or `None` after a failure. It is recorded as one `open_lines` operation. It is the first Carmen import of Scriptor.
- **`max_bytes`**: one extra byte is read to detect an oversize file, so the check does not trust `stat`. An oversize file is `TOO_LARGE`, never truncated.
- **Validation**: an unknown encoding or error handler raises `LookupError` up front, including a bad Runtime setting at construction. Invalid arguments are not recorded in history.
- **History ownership**: only Herodotus has `clear_history()`. Cicero and Ovid expose `history`, `get_history()` and `get_last_operation()` only; the owner of the history object can call `history.clear()`.
- **Tests** (`python/tests/Carmen/Cicero/`): 44 passing, in four files (cicero, livy, environment, examples). **Examples**: `cicero_01_read_text` to `cicero_04_open_lines`.
- **Docs**: new `docs/Cicero.md`. Updated `docs/Carmen.md`, `docs/Architecture.md`, `docs/Semantics.md`, `docs/Runtime.md`, `docs/Scriptor.md`, `docs/Herodotus.md`, the READMEs, and the Carmen package docstring.
- **Baseline**: the full suite passes (1017 tests).
- `TOO_LARGE` and `ENCODING_ERROR` now have producers and tests. `NO_MATCH` and `EditReport` still wait for Ovid.

### Phase 3 result

- **Code** (`python/src/Auctor/Carmen/Ovid/`): `ovid.py`, `environment.py`, `__init__.py`. `OvidEnvironmentDefaults` (`ENCODING`, `ERRORS`, `ATOMIC`, `CREATE_PARENTS`) is registered in `Runtime._default_providers`. `Auctor.Carmen` now re-exports `Cicero`, `Ovid`, `Herodotus` and `OperationHistory`.
- **API**: `write_text`, `write_bytes`, `write_lines`, `append_text`, `append_bytes`, `truncate`, `replace_text`, `insert_text`. Ovid takes `atomic` and `create_parents` in the constructor as well as `encoding` and `errors`.
- **Atomic write**: temp file with a random name in the destination directory, `fsync`, then `os.replace`. Existing permission bits are copied; a new file follows the umask; a symlink destination is written through. `overwrite=False` hard-links the temp file into place, so a lost race is `ALREADY_EXISTS` and a filesystem without hard links fails rather than writing in place. The temp file is always removed.
- **Edits**: `replace_text` and `insert_text` decode strictly whatever `errors` is, except `surrogateescape`, so a lossy policy cannot corrupt a file on write-back. `insert_text` with an offset past the end raises `ValueError` (not recorded). Empty `old` or insert `text` and `count=0` raise `ValueError`.
- **`EditReport`**: `Recorder.run` gained a `report` argument, so the report is filled in even when the history keeps nothing.
- **Tests** (`python/tests/Carmen/Ovid/`): 78 passing, in four files (ovid, livy, environment, examples). **Examples**: `ovid_01_write` to `ovid_04_history`. `NO_MATCH` and write-side `ENCODING_ERROR` now have producers and tests.
- **Docs**: new `docs/Ovid.md`. Updated `docs/Carmen.md`, `docs/Architecture.md`, `docs/Semantics.md`, `docs/Runtime.md`, `docs/Herodotus.md`, the READMEs, and the Carmen package docstring. Fixed the C++ column of the Architecture status table for Cicero.
- **Baseline**: the full suite passes (1095 tests). Linux with Python 3.14 only; Windows has not been run.

### Deviations from this plan

- `_attempt` became `Recorder.run(operation, path, action, failure, *, target=None, log=True)` in `Herodotus/_recording.py`. Besides the recorder, that module has `OperationFailed(outcome, message)` for expected failures that are not an `OSError`, `Done(value, count)` for successes that carry a count, and `classify(exc)`.
- `_contract.py` also holds `validate_root` and `FAILURE_EXCEPTIONS`, not just `PathLike` and `resolve_path`.
- `OperationHistory` takes `max_records` (default: the Runtime `MAX_HISTORY` setting).
- `copy` takes `recursive=False` as well as `overwrite`. Directory copy and move reject a destination inside the source.
- `find` checks the base is a directory first, because older glob implementations return nothing for a bad base.
- `FileInfo` has `to_dict()`, and is exported with the other Herodotus names.
- Added `docs/Herodotus.md` and a Carmen README, which the plan did not list.
- Re-exporting `Cicero`, `Ovid`, `Herodotus` and `OperationHistory` from `Auctor.Carmen` was done in Phase 3, as planned.

### Known limitations carried forward

These are documented in `docs/Herodotus.md`. Decide in later phases whether any needs changing.

- `move` without `overwrite` is check-then-act, and cross-device `move` is copy-and-delete.
- `copy` with `overwrite` writes in place and can leave a partial file. Recursive `copy` has no rollback. Ovid's atomic write is the model if this needs improving.
- A non-empty `remove_dir` is classified `OTHER_ERROR`; there is no dedicated outcome.
- Invalid arguments (including an embedded NUL in a path) are not recorded in history.
- `NO_MATCH` has no producer yet, and Ovid must add a test that produces it. `EditReport` is defined but unused until Ovid. Cicero now produces `TOO_LARGE` and `ENCODING_ERROR`; Ovid's encode failure should add a test for `ENCODING_ERROR` on the write side.
- Tests ran on Linux with Python 3.14 only. The package supports 3.10 and newer, and Windows has not been run.

### What Cicero and Ovid should reuse

- Build a `Recorder("Cicero", history, livy)` in the constructor and run each operation through `recorder.run(...)`. Raise `OperationFailed(OperationOutcome.TOO_LARGE, ...)` for a size limit, or return `Done(value, count)` to record a count.
- Use `resolve_path` and `validate_root` from `Auctor.Carmen._contract`, and let `OSError` and `UnicodeError` reach `run`.
- Register `CiceroEnvironmentDefaults` and `OvidEnvironmentDefaults` in `Runtime._default_providers`, in the same change that adds them.
- Test files have no `__init__.py`, so basenames must be unique: use `test_carmen_<component>_*.py`. The examples test uses `parents[4]` to find the repository root.
- Update `docs/Carmen.md` (status table, limitations) and add Cicero and Ovid reference pages (or sections) as each component lands.

## 1. Current state

- Original state, before Phase 1: all four `Carmen` `__init__.py` files were docstring-only skeletons. Herodotus, Cicero and Ovid are now all implemented (section 0).
- Architecture intent (`docs/Architecture.md`, `docs/Semantics.md`, `docs/Concepts.md`):
  - Carmen moves information between the filesystem and memory. Scriptor interprets it. Livy explains failures. Carmen does not interpret content.
  - Cicero reads. Ovid writes and edits. Herodotus covers discovery, mutation, and operation history.
  - Expected operational failure becomes the operation's normal failure value. Programming errors raise exceptions.
  - Carmen operations record every attempt in Herodotus history and report diagnostic detail through Livy.
  - `root` is path context (`root / path`), not authorization.
- Conventions to match (from Livy, Stylus.TTY, Scriptor, Runtime):
  - Instance-oriented API with explicit lifecycle. No global logger.
  - Frozen dataclasses for result/record types (like `Livy.Failure`).
  - `EnvironmentDefaults` subclass per package, registered in `Runtime._default_providers`.
  - Per-component tests, examples, run scripts, and docs page.

## 2. Cross-cutting design decisions

These must be settled before Herodotus code is written, because Cicero and Ovid depend on them. Section 8 records the decisions made on the open questions.

### 2.1 API shape

- **Decided (Q1): classes only.** Carmen has no module-level convenience functions and no hidden global state. History and diagnostics are always explicit. Wrappers can be added later without breaking callers.
- Constructor arguments are shared by all three: `root: PathLike | None = None`, `history: OperationHistory | None = None`, `livy: Livy | Category | None = None`.
- Names are snake_case in Python and map 1:1 to PascalCase in C++ (`read_text` / `ReadText`).

### 2.2 Path handling

- `resolve(root, path)` is `Path(root) / path` when `root` is given, else `Path(path)`.
- **Decided (Q2): pathlib semantics.** An absolute `path` replaces `root`, and `..` is allowed. Document it loudly as "root is context, not a sandbox". Do not add containment, since that would be an authorization feature. An explicit `is_within(root, path)` predicate in Herodotus is a possible later addition.
- Accept `str | os.PathLike`. A wrong type is a programming error: `TypeError`. An empty string is `ValueError`.
- Do not expand `~` or environment variables.

### 2.3 Failure model (from Semantics.md)

| Family | Success | Expected failure |
|---|---|---|
| Read | content | `None` |
| Discovery (list, find) | list of paths | empty list |
| Predicates (`exists`, `is_file`, `is_dir`) | `True` | `False` (a normal answer, not an error) |
| Mutation and write | `True` | `False` |
| Invalid arguments | n/a | `TypeError` / `ValueError` |

- Expected failures: `FileNotFoundError`, `PermissionError`, `IsADirectoryError`, `NotADirectoryError`, `FileExistsError`, and other `OSError`s from the OS. Carmen catches `OSError` and `UnicodeError` and converts them to the failure value.
- Do not catch everything. Unexpected exceptions propagate.
- **Decided (Q3):** a missing target (`FileNotFoundError`) is logged at `warning`; every other expected failure is logged at `error`. Livy sets last failure only for `error`, so a missing file does not set it. History records every attempt regardless. Predicates such as `exists` never log, because `False` is a normal answer.
- **Decided (Q5):** the return value stays `bool` / `None` / empty list, but every history record also carries an `OperationOutcome` enum that says why (section 3.2). Edit operations additionally accept an optional `report` argument (section 5.2).

### 2.4 Diagnostics and Livy

- Livy is optional and injected. Carmen never creates or initializes a Livy, because implicit initialization emits a `RuntimeWarning`.
- When a Livy is supplied, Carmen uses a category named `"Carmen"`, or `"Carmen.<Component>"` per component. These are plain strings chosen by Carmen as a consumer of Livy. Use `livy.create_category`, which is idempotent.
- Carmen never imports Livy at module scope in a way that forces initialization. Livy has no dependency on Carmen, so there is no import cycle.

### 2.5 Content and encoding boundary

- Cicero and Ovid move bytes and text only. They do not parse. Parsing and serialization are the caller's job, composed with Scriptor.
- Defaults: text encoding `utf-8`, `errors="strict"`. A decode failure is an expected failure and returns `None`.
- Newline handling: read and write with `newline=""` so Carmen does not silently translate line endings. This keeps Scriptor's "preserve unrelated source text" guarantees intact when a file is read, edited in memory, and written back.
- The optional Scriptor convenience (for example "read JSON") is deferred (section 6).

### 2.6 Shared internal module

Add `Carmen/_contract.py`, in the style of `Scriptor/_contract.py`, holding:

- `PathLike` alias.
- `resolve_path(root, path)`.
- `_failure_exceptions = (OSError, UnicodeError)`.
- A small `_attempt(...)` helper or context manager that runs an operation, records it into history, logs it to Livy, and returns the success flag and result. Cicero and Ovid use it, so recording behavior lives in one place.

The `_attempt` helper depends on Herodotus history types, so it lives in `Herodotus` (internal module `Herodotus/_recording.py`) and `Carmen/_contract.py` holds only path code. This avoids a Carmen-to-Herodotus cycle.

### 2.7 Package settings

One `EnvironmentDefaults` subclass per component, under namespaces `Carmen.Herodotus`, `Carmen.Cicero`, and `Carmen.Ovid`. Values must be scalar.

| Namespace | Key | Default | Meaning |
|---|---|---|---|
| `Carmen.Herodotus` | `MAX_HISTORY` | `1000` | Records retained per history. `0` disables recording. |
| `Carmen.Cicero` | `ENCODING` | `"utf-8"` | Default text encoding |
| `Carmen.Cicero` | `ERRORS` | `"strict"` | Default decode error policy |
| `Carmen.Ovid` | `ENCODING` | `"utf-8"` | Default text encoding |
| `Carmen.Ovid` | `ERRORS` | `"strict"` | Default encode error policy |
| `Carmen.Ovid` | `ATOMIC` | `True` | Write through a temp file and replace |
| `Carmen.Ovid` | `CREATE_PARENTS` | `False` | Create missing parent directories on write |

- Register the three providers in `Runtime._default_providers` (`python/src/Auctor/Runtime/runtime.py`).
- Instances take a snapshot at construction, as `TTY` does. They do not re-read Runtime later.
- Constructor arguments override the snapshot.
- Adding providers changes the default aggregate mapping. Update the tests that assert the full mapping:
  - `python/tests/Auctor/test_environment_defaults.py`
  - `python/tests/Runtime/test_runtime_environment.py`
  - `python/tests/Stylus/TTY/test_stylus_tty_tty.py`
  Check each for exact-equality assertions. Register each provider in the same step that adds its defaults.

## 3. Phase 1: Herodotus

Herodotus is first because it defines the history types and recording helper that Cicero and Ovid call. Its operations (discovery and mutation) are also the simplest to test in isolation.

### 3.1 Files

```text
python/src/Auctor/Carmen/Herodotus/
|-- __init__.py        public exports
|-- environment.py     HerodotusEnvironmentDefaults
|-- history.py         OperationRecord, OperationOutcome, EditReport, OperationHistory
|-- _recording.py      internal attempt/record/log helper (shared with Cicero and Ovid)
`-- herodotus.py       Herodotus class (discovery + mutation)
```

### 3.2 History types

`OperationRecord` is a frozen dataclass, in the style of `Livy.Failure`:

| Field | Type | Notes |
|---|---|---|
| `sequence` | `int` | Monotonic per history, starting at 1 |
| `operation` | `str` | For example `"read_text"`, `"write_text"`, `"list_dir"`, `"move"` |
| `component` | `str` | `"Cicero"`, `"Ovid"`, or `"Herodotus"` |
| `path` | `str` | Resolved path as a string |
| `target` | `str \| None` | Second path for `copy` and `move` |
| `succeeded` | `bool` | The simple outcome |
| `outcome` | `OperationOutcome` | Why the operation ended as it did (see below) |
| `count` | `int \| None` | Items affected, for operations where that is meaningful (for example replacements made). `None` otherwise. |
| `error` | `str \| None` | Exception type name and message when an expected failure occurred |
| `timestamp` | `str` | ISO 8601 UTC, same format as `Failure` |

- `to_dict()` returns a plain dictionary.
- The record does not store file contents, to avoid memory growth and leaking data into history.

`OperationOutcome` is an enum shared by all of Carmen and defined in Herodotus. It maps to a C++ `enum class`.

| Member | Meaning |
|---|---|
| `SUCCEEDED` | The operation did what was asked |
| `NO_MATCH` | An edit found nothing to change; the file was left untouched |
| `NOT_FOUND` | The target (or a required parent) does not exist |
| `ALREADY_EXISTS` | The destination exists and overwrite was not allowed |
| `DENIED` | Permission error |
| `WRONG_TYPE` | A file was expected and a directory found, or the reverse |
| `TOO_LARGE` | A `max_bytes` limit was exceeded |
| `ENCODING_ERROR` | Decode or encode failure |
| `OTHER_ERROR` | Any other expected `OSError` |

- `succeeded` is `True` only for `SUCCEEDED`. Predicates record `SUCCEEDED` for both `True` and `False` answers.
- The member list is provisional and is finalized while implementing Herodotus. Each member needs a test that produces it.

`EditReport` is a small mutable dataclass (`outcome: OperationOutcome | None`, `count: int | None`) that a caller may pass to edit operations (section 5.2). It is a caller-owned copy of what the history record holds, so it is thread-safe where a shared history is not.

`OperationHistory`:

- Bounded `collections.deque(maxlen=MAX_HISTORY)`, guarded by `threading.RLock`.
- `record(...)`, `entries()` (snapshot tuple, oldest first), `last()`, `failures()`, `filter(operation=None, path=None, succeeded=None)`, `clear()`, `__len__`.
- One history per instance. A history can be shared by passing the same object to several Carmen classes, so Cicero, Ovid, and Herodotus operations interleave in one timeline.
- No persistence. Writing history to disk is a caller decision, and could go through Ovid plus Scriptor JSON Lines.

### 3.3 Herodotus operations

Discovery (returns value or empty/False):

| Method | Returns | Notes |
|---|---|---|
| `exists(path)` | `bool` | |
| `is_file(path)` / `is_dir(path)` / `is_symlink(path)` | `bool` | |
| `list_dir(path)` | `list[Path]` | Sorted, non-recursive. Empty on failure. |
| `find(path, pattern="*", recursive=True)` | `list[Path]` | `glob`/`rglob`. Sorted. Empty on failure. |
| `stat(path)` | `FileInfo \| None` | Frozen dataclass: `size`, `modified` (ISO 8601 UTC), `is_file`, `is_dir`, `is_symlink` |

Mutation (`True` / `False`):

| Method | Notes |
|---|---|
| `make_dir(path, parents=True, exist_ok=True)` | |
| `remove_file(path)` | Never removes directories |
| `remove_dir(path, recursive=False)` | `recursive=True` uses `shutil.rmtree`. The default removes only empty directories. |
| `copy(source, destination, overwrite=False)` | File copy. Directory copy needs an explicit `recursive=True`. |
| `move(source, destination, overwrite=False)` | |

- Predicates are discovery queries. A `False` result is a normal answer, not a failure, so they are recorded as succeeded and Livy is not told.
- `overwrite=False` with an existing destination is an expected failure (`False`), not an exception.
- Destructive operations never prompt. Confirmation is the caller's policy (Stylus.Prompt is available for that).
- Does not follow symlinks into `remove_dir(recursive=True)`. `shutil.rmtree` refuses symlinks at the top level, and that refusal is an expected failure.

### 3.4 History access

`Herodotus` exposes `history` (the `OperationHistory`). Convenience passthroughs: `get_history()`, `get_last_operation()`, `clear_history()`.

### 3.5 Tests (`python/tests/Carmen/Herodotus/`)

Use `tmp_path`. Cover:

- `test_carmen_herodotus_history.py`
  - Bounded retention and eviction order.
  - `MAX_HISTORY=0` disables recording.
  - Sequence monotonicity.
  - Filter semantics.
  - Thread-safe concurrent recording.
  - `OperationRecord` is frozen and `to_dict` round-trips.
- `test_carmen_herodotus_herodotus.py`
  - Each operation on success and on each expected failure (missing path, permission error via a monkeypatched function, destination exists, not-a-directory).
  - Invalid arguments raise `TypeError`/`ValueError`.
  - `root` resolution and absolute-path override.
  - Each attempt is recorded, successful or not.
  - Returned lists are sorted.
- `test_carmen_herodotus_livy.py`
  - With an injected Livy: failures reach the `Carmen.Herodotus` category and set the last failure only at `error` level.
  - Without a Livy: no log files are created and no warnings occur.
- `test_carmen_herodotus_environment.py`
  - Defaults values and namespace.
  - Instance snapshot behavior and constructor override.
- `test_carmen_herodotus_examples.py`
  - Same pattern as `tests/Livy/test_livy_examples.py` (run with `-W error`, assert no leftover files, no stderr).
- Platform note: POSIX permission tests are skipped on Windows. Symlink tests are skipped where symlinks are unavailable.

### 3.6 Examples (`examples/python/carmen/herodotus/`)

- `herodotus_01_discovery.py`: exists, list, find, stat.
- `herodotus_02_mutation.py`: make, copy, move, remove inside a `tempfile` directory.
- `herodotus_03_history.py`: inspect and filter operation history.
- `herodotus_04_livy.py`: inject Livy, show a failed operation in the log and in last failure.

Examples must clean up after themselves, because the example tests assert the working directory stays empty.

### 3.7 Tooling and docs

- Scripts and tools, mirroring `Livy`:
  - `python/tools/Carmen/{run_tests.py,run_examples.py,clean.py}`
  - `python/scripts/Carmen/{run_tests,run_examples,clean}.{sh,bat}`
  - Add `"Carmen"` to `SUITES` in `python/tools/run_tests.py`, to `RUNNERS` in `python/tools/run_all_examples.py`, and to `CLEAN_TOOLS` in `python/tools/clean.py`.
  - Check the aggregate shell and batch scripts under `python/scripts/` for per-module lists.
  - **Decided (Q6):** one runner for the whole package, as Livy and Stylus do. Targeting a component uses pytest arguments, which `run_tests.py` forwards. Per-component example runners can be added later without breaking anything.
- Docs:
  - New `docs/Carmen.md` with sections Herodotus, Cicero, and Ovid (as `docs/Livy.md` does).
  - Update the Architecture status table (Carmen row), the README status paragraph, `docs/Semantics.md` ("not yet implemented for Carmen" sentence), and the `docs/Runtime.md` "Current scope" section.
  - Update the Carmen package docstrings and `python/README.md` if it lists components.
  - Add `docs/Carmen.md` to the Doxygen inputs if docs are enumerated.

### 3.8 Exit criteria

Status: all met. Verified on Linux with Python 3.14 only.

- [x] All Herodotus tests and examples pass on Linux, and are written so they pass on Windows.
- [x] `Runtime` aggregates `Carmen.Herodotus.*`. No existing test asserted the full default mapping, so none needed updating.
- [x] Public symbols are exported from `Auctor.Carmen.Herodotus` and type-hinted. `docs/Carmen.md` and `docs/Herodotus.md` cover Herodotus.

## 4. Phase 2: Cicero

Depends on Phase 1: `OperationHistory`, `_recording`, `resolve_path`, and the tooling.

### 4.1 Files

```text
python/src/Auctor/Carmen/Cicero/
|-- __init__.py
|-- environment.py     CiceroEnvironmentDefaults
`-- cicero.py          Cicero class
```

### 4.2 Operations

| Method | Returns on success | On expected failure |
|---|---|---|
| `read_text(path, encoding=None, errors=None, max_bytes=None)` | `str` | `None` |
| `read_bytes(path, max_bytes=None)` | `bytes` | `None` |
| `read_chunk(path, offset, size)` | `bytes` | `None` |

- **Decided (Q4): no lazy iteration and no line-oriented methods in Cicero.** A generator can fail mid-iteration, which does not fit "return value or `None`". Instead, Cicero reads the whole file in one all-or-nothing call, so open errors, decode errors, and size limits are all handled at read time. Line access is an in-memory concern and belongs to Scriptor.
  - Because of this, the earlier `read_lines`, `read_head`, and `read_tail` are dropped from Cicero. They duplicate what the Scriptor line reader does, and they would put line-splitting rules in two places.
  - Add a **Scriptor `LineReader`** as a separate, small task that Cicero's example and tests depend on. It is built from a `str`, so it cannot fail.
    - API: `read_next_line()` returns the next line or `None` at the end, plus `peek_line()`, `reset()`, `line_number`, and `is_exhausted`.
    - Line endings are kept by default (`keepends=True`), so the original text can be rebuilt exactly.
    - Lines split only on `\n`, `\r\n`, and `\r`. It does not use `str.splitlines()`, which also splits on `\x0b`, `\x0c`, `\x1c-\x1e`, `\x85`, `\u2028`, and `\u2029` and would break the "preserve source text" promise.
    - Memory use equals file size. `max_bytes` bounds it. Streaming very large files stays deferred (section 6).
  - Intended usage: `text = cicero.read_text(path)`, then if `text is not None`, `reader = LineReader(text)`.
- **Future convenience (not in this plan):** a Cicero `open_lines(path) -> LineReader | None` that combines the read and the reader. It would be the first Carmen import of Scriptor, so it waits until the `LineReader` pair is seen in real use. It would record one `open_lines` read in history and return `None` on any read failure.
- `max_bytes: int | None` on `read_text` and `read_bytes`. If the file is larger, it is an expected failure (`None`), not a truncated read, so a partial read is never mistaken for a complete one.
- An empty file returns `""` or `b""`, never `None`. The `None` / empty distinction must hold in tests, because it is easy to get wrong with truthiness checks.
- Decoding uses `newline=""` (section 2.5), so line endings are preserved.
- Detecting a BOM (`utf-8-sig`) is a caller-chosen `encoding`. Carmen does not guess encodings. The `chardet` dev dependency exists, but guessing is a policy, and the library should not depend on it at runtime.
- Argument validation raises:
  - `ValueError` for negative `offset`/`size`/`max_bytes`/`lines`.
  - `TypeError` for wrong types.
  - `LookupError` from an unknown encoding name, treated as a programming error and not caught.
- Every call is recorded in history with operation name, resolved path, success, outcome, and error text. Content is never recorded.

### 4.3 Scriptor composition

- No Scriptor import in the first pass. Cicero returns `str` and the caller calls `Scriptor.JSON.parse_json(text)`.
- The example shows the composition (`Cicero.read_text` then `Config.get_value` then Livy), consistent with `docs/Concepts.md`.
- Revisit convenience readers (`read_json`) only if three or more consumers repeat the same pair. They would live in Cicero as thin wrappers and return `None` on either a read failure or a parse failure, with the cause in Livy.

### 4.4 Tests (`python/tests/Carmen/Cicero/`)

- Success: text and bytes, an empty file, multibyte content, CRLF preserved, chunk bounds (offset past EOF returns `b""`).
- Cicero text feeds a Scriptor `LineReader` in the composition test.
- Expected failures: missing file, a directory passed as a file, permission error, decode error under `strict`, `max_bytes` exceeded.
- `errors="replace"` makes a bad byte sequence succeed.
- Invalid arguments: wrong types, negatives, an unknown encoding raising `LookupError`.
- History: every read is recorded, including failures. No content is stored in records.
- Livy: injected category receives failures, and none is created without a Livy.
- `root` handling. Settings snapshot and constructor override.
- Examples test, as in Phase 1.

### 4.5 Examples (`examples/python/carmen/cicero/`)

- `cicero_01_read_text.py`
- `cicero_02_failures.py`: `None` handling, with the cause from Livy and history.
- `cicero_03_with_scriptor.py`: read a file, then parse and query it with Scriptor.

### 4.6 Exit criteria

- All tests and examples pass.
- `Carmen.Cicero.*` defaults are registered in Runtime.
- The Cicero section of `docs/Carmen.md` is written.
- Architecture, README, and Semantics statuses are updated for reads.

## 5. Phase 3: Ovid

Depends on Phases 1 and 2. Cicero is used in tests to verify what Ovid wrote. Ovid is the riskiest component because it can lose data, so it is last and gets the strictest semantics.

### 5.1 Files

```text
python/src/Auctor/Carmen/Ovid/
|-- __init__.py
|-- environment.py     OvidEnvironmentDefaults
`-- ovid.py            Ovid class
```

### 5.2 Operations

| Method | Notes |
|---|---|
| `write_text(path, text, encoding=None, errors=None, overwrite=True)` | Returns `True` / `False` |
| `write_bytes(path, data, overwrite=True)` | |
| `append_text(path, text, encoding=None, errors=None)` | Creates the file if missing |
| `append_bytes(path, data)` | |
| `write_lines(path, lines, newline="\n", ...)` | Joins lines. A trailing newline is added only when `lines` is non-empty. |
| `replace_text(path, old, new, count=-1, report=None)` | Read-modify-write. Returns `False` if the file is unreadable or `old` is not found. |
| `insert_text(path, text, offset, report=None)` | Offset in characters, validated against the content length. |
| `truncate(path, size=0)` | |

- **Atomic writes** (`ATOMIC=True` by default): write to a temporary file in the destination directory, `flush` and `os.fsync`, then `os.replace`. The temp file is removed on failure. This guarantees that an existing file is never left half-written. It is Ovid's main reason to exist beyond `Path.write_text`. Preserve existing file permission bits. Where `os.replace` fails (for example some network filesystems), return `False`. Do not fall back silently to a non-atomic write.
- **Newlines**: write with `newline=""`. No translation, symmetric with Cicero.
- `overwrite=False`: an existing destination is an expected failure (`False`), implemented using exclusive creation (`x` mode, or `os.link` / `O_EXCL` for the atomic path) to avoid a check-then-write race.
- `CREATE_PARENTS`: when true, missing parent directories are created. When false, a missing parent is an expected failure.
- Append is not atomic. Document it (`O_APPEND` behavior only).
- Edit operations (`replace_text`, `insert_text`) are implemented as read, then in-memory edit, then atomic write. They read via the same decode settings, so a round trip preserves content byte-for-byte aside from the intended edit.
- Concurrency: no cross-process locking in this phase. Document that two writers racing is last-writer-wins, but each write is atomic.
- **Decided (Q5): a no-op edit returns `False`.** When `old` is not found, `replace_text` does not write the file (so mtime and content are untouched) and returns `False`. The reason is `OperationOutcome.NO_MATCH`, recorded in history and logged to Livy at `warning`, so it does not set last failure.
- **Outcome detail on edits:** the return stays `bool`. The history record carries the `OperationOutcome` and `count` (replacements made). Edit operations also accept an optional `report: EditReport | None`. When supplied, Ovid fills in `outcome` and `count` before returning. It is only on edit operations, where a count is meaningful, and it is the Python equivalent of a C++ out parameter. Reading `ovid.history.last()` gives the same information without the argument.
- Configuration edits stay with Scriptor.Config. The documented flow is Cicero reads, Scriptor.Config edits, and Ovid writes the returned string. Ovid does not understand formats.
- Validation raises `TypeError` for a non-`str` `text` or non-`bytes` `data`, `ValueError` for a negative `offset`/`size`/`count` misuse, and `LookupError` for an unknown encoding.
- History records each attempt with `target=None`, and never the content.

### 5.3 Tests (`python/tests/Carmen/Ovid/`)

- Round trips via Cicero: text, bytes, empty content, multibyte, CRLF preserved.
- `overwrite=False` on an existing file. Overwrite replaces content.
- Atomicity (inject a failure mid-write by monkeypatching `os.replace` or `os.fsync`):
  - the original content is intact.
  - no temp files are left in the directory.
- A non-atomic mode writes in place.
- Permission preservation on replace (POSIX only).
- Missing parent: `False` when `CREATE_PARENTS` is off, created when on.
- A directory as the destination returns `False`. A read-only directory returns `False` (POSIX only).
- Append: creates the file, appends on repeat, bytes and text.
- `replace_text`: count, no match returns `False` with `NO_MATCH` and the file untouched (mtime unchanged), `report` is filled in when supplied, unreadable file returns `False`, file untouched on failure.
- `insert_text`: boundaries (0, end, past end raises `ValueError`).
- `truncate`: shrink and extend.
- Encode error under `strict` returns `False` and leaves the original file intact.
- Invalid argument types.
- History and Livy integration, as in earlier phases.
- Cross-component test: one shared `OperationHistory` across Herodotus, Cicero, and Ovid shows a single ordered timeline.
- Composition test with Scriptor: Cicero reads JSON config text, `Config.set_value` edits it, Ovid writes it, and the unrelated text is preserved.

### 5.4 Examples (`examples/python/carmen/ovid/`)

- `ovid_01_write.py`
- `ovid_02_edit.py`: `replace_text`, `insert_text`, `append_text`
- `ovid_03_config_roundtrip.py`: Cicero, then Scriptor.Config, then Ovid
- `ovid_04_history.py`: a shared history across all three, printed as a timeline

### 5.5 Exit criteria

- All tests and examples pass on Linux, and the Windows-sensitive paths (temp file replace, permission checks) are guarded or skipped.
- `Carmen.Ovid.*` defaults are registered.
- `docs/Carmen.md` is complete.
- The Architecture table marks Carmen as implemented, and the "not yet implemented" notes in `docs/Semantics.md` and `docs/Runtime.md` are removed or updated.
- `python/src/Auctor/Carmen/__init__.py` re-exports `Cicero`, `Ovid`, `Herodotus`, and `OperationHistory`, and updates its docstring.

## 6. Deferred (explicitly not in these three phases)

- File locking and cross-process coordination.
- Convenience readers and writers that call Scriptor (`read_json`, `write_json`).
- Streaming or lazy reading of very large files. A stateful reader handle with a `read_next()` that returns `None` at end or on error is the likely shape. It needs its own design.
- A Cicero `open_lines(path)` convenience that returns a Scriptor `LineReader` (section 4.2).
- Persisting history.
- Directory watching.
- Encoding detection.
- Sandboxing and authorization (will not be added; `root` stays context only).
- Runtime lifecycle integration. `docs/Runtime.md` says Runtime does not yet manage Herodotus. Make that a later change, once Runtime has a service lifecycle.
- C++ implementation.

## 7. Risks

| Risk | Mitigation |
|---|---|
| Recording behavior diverges between components | One internal `_recording` helper in Herodotus, used by all three |
| `None` vs empty-content confusion on reads | Explicit tests for empty files in Cicero. Docs state it. |
| Data loss on write failure | Atomic writes by default, with failure-injection tests |
| Test fragility across OSes | Skip markers for POSIX permissions and symlinks. Use `tmp_path` only. |
| Registering providers breaks full-mapping assertions in existing tests | Register each provider with its phase, and update the three test files in the same change |
| History memory growth | Bounded deque, no content stored |
| Livy implicit-init warnings leaking into Carmen | Never construct a Livy inside Carmen. Examples run under `-W error`. |

## 8. Decisions

All six questions are settled.

| # | Question | Decision |
|---|---|---|
| 1 | Module-level convenience functions? | No. Classes only (section 2.1). |
| 2 | Absolute `path` with `root`? | pathlib semantics: absolute wins, `..` allowed, no containment (section 2.2). |
| 3 | Livy level for "not found"? | `warning`. Every other expected failure is `error` (section 2.3). |
| 4 | Lazy line iteration? | Deferred. Cicero reads whole files all-or-nothing, and a Scriptor `LineReader` provides `read_next_line()`. A Cicero `open_lines` convenience is noted for later (section 4.2). |
| 5 | `replace_text` with no match? | `False`, file untouched. `OperationOutcome` and `count` live on the history record, and edit operations take an optional `report` (sections 3.2 and 5.2). |
| 6 | Runners? | One Carmen test runner and one example runner (section 3.7). |

New work that came out of these decisions:

- `OperationOutcome` and `EditReport` in Herodotus (Phase 1).
- A Scriptor `LineReader` (before or alongside Phase 2, with its own tests and docs in `docs/Scriptor.md`).

## 9. Suggested order of work

1. ~~Phase 1: Herodotus~~ (done: `_contract.py`, history types, `_recording.py`, defaults, `Herodotus`, Runtime registration, tests, examples, tooling, docs).
2. ~~Scriptor `LineReader`~~ (done: `Scriptor/Lines`, tests, examples, tooling, docs).
3. ~~Phase 2: Cicero~~ (done, including `open_lines`).
4. ~~Phase 3: Ovid~~ (done).
5. ~~Final doc sweep~~ (done).
