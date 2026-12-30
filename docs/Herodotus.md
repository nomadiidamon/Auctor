@addtogroup python_herodotus
@anchor herodotus

Herodotus is the part of Carmen that discovers and changes the filesystem and
keeps the history of Carmen operations. Its name honors the Greek historian
Herodotus, author of *The Histories*: the shared `OperationHistory` records
attempted operations and their outcomes. Each `Herodotus` instance has an
optional `root`, an `OperationHistory`, and an optional Livy category.

Herodotus is implemented in Python. The C++ implementation is planned. See [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html) for the shared conventions and for [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html) and [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html), which use the same history.

## Package layout

| Module | Contents |
|---|---|
| `Auctor/Carmen/_contract.py` | Path handling shared by all Carmen components: `PathLike`, `resolve_path()`, `validate_root()` |
| `Auctor/Carmen/Herodotus/herodotus.py` | `Herodotus`, `FileInfo` |
| `Auctor/Carmen/Herodotus/history.py` | `OperationHistory`, `OperationRecord`, `OperationOutcome`, `EditReport` |
| `Auctor/Carmen/Herodotus/lock.py` | `FileLock` advisory sidecar locking |
| `Auctor/Carmen/Herodotus/environment.py` | `HerodotusEnvironmentDefaults` |
| `Auctor/Carmen/Herodotus/_recording.py` | Internal helper that runs, records, and reports an operation. Shared with Cicero and Ovid; not public API. |

The public names are importable from `Auctor.Carmen.Herodotus`.

## Constructing

Illustrative constructor usage; see @ref herodotus_01_discovery.py "herodotus_01_discovery.py" for a runnable example:

```python
from Auctor.Carmen.Herodotus import Herodotus, OperationHistory

herodotus = Herodotus(root="project", history=None, livy=None, lock=None)
```

| Argument | Meaning |
|---|---|
| `root` | Path context. Relative paths become `root / path`. `None` uses paths as given. |
| `history` | An `OperationHistory` to record into. `None` creates a private one. |
| `livy` | A `Livy` or a `Category`. `None` disables diagnostics. |
| `lock` | Guard moves without overwrite using the destination sidecar. `None` uses the Runtime setting. |

- A wrong type for any argument raises `TypeError`. An empty string for `root` raises `ValueError`.
- With a `Livy`, Herodotus uses the category `Carmen.Herodotus` (`create_category` is idempotent). With a `Category`, that category is used as given.
- Herodotus never creates, initializes, or shuts down a Livy. The caller owns its lifecycle, and an uninitialized Livy behaves as described in [Livy](https://nomadiidamon.github.io/Auctor/livy.html).
- Several instances, and Cicero and Ovid, can share one timeline by passing the same `OperationHistory`.

## Paths

`root` is context, not a sandbox. The rules are plain `pathlib` rules:

- `Path(root) / path` is used when `root` is set.
- An absolute `path` replaces `root`.
- `..` is allowed and can leave `root`.
- `find` patterns are not confined to the search directory: a pattern beginning with `..` can return matches outside both that directory and `root`.
- `~` and environment variables are not expanded.
- `str` and `os.PathLike` are accepted. Anything else (including `bytes`) raises `TypeError`. An empty string raises `ValueError`.

Authorization belongs to the application.

## Operations

### Discovery

| Method | Returns | Failure value |
|---|---|---|
| `exists(path)` | `bool` | `False` |
| `is_file(path)` | `bool` | `False` |
| `is_dir(path)` | `bool` | `False` |
| `is_symlink(path)` | `bool` | `False` |
| `list_dir(path)` | `list[Path]`, sorted, non-recursive | `[]` |
| `find(path, pattern="*", recursive=True)` | `list[Path]`, sorted | `[]` |
| `stat(path)` | `FileInfo` | `None` |
| `is_within(root, path)` | Whether the resolved path is within `root` | `False` |

`FileInfo` is a frozen dataclass: `size`, `modified` (ISO 8601, UTC), `is_file`, `is_dir`, `is_symlink`, with `to_dict()`.
`is_within` is a read-only path check, not an authorization boundary; it does not record an operation.

### Mutation

| Method | Notes |
|---|---|
| `make_dir(path, parents=True, exist_ok=True)` | |
| `remove_file(path)` | Removes a file or a symlink. Never removes a directory. |
| `remove_dir(path, recursive=False)` | Empty directories only, unless `recursive=True` (`shutil.rmtree`). |
| `copy(source, destination, overwrite=False, recursive=False)` | A file, or a directory tree when `recursive=True`. |
| `move(source, destination, overwrite=False)` | A file or a directory. |

All return `True` on success and `False` on an expected failure.

Destructive operations never prompt. Confirmation is the caller's policy.

## Failure model

An expected operational failure is the operation's normal failure value, as described in [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html). Herodotus catches `OSError` and `UnicodeError` and nothing else.

| Situation | Result |
|---|---|
| Missing path, permission error, wrong kind of entry, destination exists, any other `OSError` | Failure value, recorded, and reported to Livy |
| A predicate answers `False` | A normal answer: recorded as succeeded, never reported |
| Wrong argument type, empty path, empty or non-string `pattern` | `TypeError` or `ValueError`, not recorded |
| Any other exception | Propagates, not recorded |

### Outcomes

Every history record carries an `OperationOutcome`. `succeeded` is true only for `SUCCEEDED`.

| Outcome | Produced by Herodotus when | Livy level |
|---|---|---|
| `SUCCEEDED` | The operation did what was asked, including a predicate answering `False` | none |
| `NOT_FOUND` | A target or a required parent does not exist (`FileNotFoundError`) | `warning` |
| `ALREADY_EXISTS` | A destination exists and was not allowed to be replaced (`FileExistsError`) | `error` |
| `DENIED` | `PermissionError` | `error` |
| `WRONG_TYPE` | A file was expected and a directory found, or the reverse (`IsADirectoryError`, `NotADirectoryError`) | `error` |
| `NAME_TOO_LONG` | A filesystem name or path component exceeds the platform limit (`ENAMETOOLONG`, or Windows filename-exceeds-range errors) | `error` |
| `NOT_EMPTY` | A directory passed to `remove_dir` contains entries and `recursive=False` | `error` |
| `SYMLINK_LOOP` | Resolving a path followed too many symbolic links (`ELOOP`, or the Windows cannot-resolve-name error) | `error` |
| `LOCKED` | An advisory sidecar lock could not be acquired within the timeout | `warning` |
| `INVALID_CONTENT` | A Scriptor parse or serialization wrapper could not interpret or represent content | `error` |
| `OTHER_ERROR` | Any other `OSError`, for example a directory copied into itself or a refused symlink | `error` |
| `TOO_LARGE`, `ENCODING_ERROR` | Never from Herodotus. Cicero produces them (a `max_bytes` limit, a decode failure). | `error` |
| `NO_MATCH` | Never from Herodotus. Ovid produces it when `replace_text` finds nothing to replace. | `warning` |

Livy only sets its last failure for `error`, so a missing target does not set it. See [Livy](https://nomadiidamon.github.io/Auctor/livy.html).

## History

`OperationHistory(max_records=None)` is a bounded, thread-safe timeline of `OperationRecord` objects.

Illustrative history operations; see @ref herodotus_03_history.py "herodotus_03_history.py" for a runnable example:

```python
history = herodotus.history
history.entries()                         # snapshot tuple, oldest first
history.last()                            # newest record, or None
history.failures()                        # records that did not succeed
history.filter(operation="copy", path="a.txt", succeeded=False)
history.clear()
len(history)
```

`OperationRecord` is a frozen dataclass:

| Field | Meaning |
|---|---|
| `sequence` | Starts at 1 and only increases, even across `clear()` |
| `operation` | Method name, for example `"list_dir"` |
| `component` | `"Herodotus"`, `"Cicero"`, or `"Ovid"` |
| `path` | The resolved path as a string. For `copy` and `move`, the source. |
| `target` | The destination for `copy` and `move`, otherwise `None` |
| `succeeded`, `outcome` | The simple result and the reason |
| `count` | Items affected, for operations where that is meaningful; always `None` in Herodotus |
| `error` | Exception type and message after a failure, otherwise `None` |
| `timestamp` | ISO 8601, UTC |

`to_dict()` returns a plain dictionary, with `outcome` as its string value. File contents are not stored as a separate field, but parser errors can include source excerpts.

Convenience passthroughs on `Herodotus`: `get_history()`, `get_last_operation()` and `clear_history()`. Herodotus is the historian, so it is the only component with `clear_history()`; Cicero and Ovid cannot clear a history they may share.

`EditReport` (`outcome`, `count`) is filled in by Ovid's edit operations (`replace_text`, `insert_text`). Herodotus does not use it.

### Settings

| Key | Default | Meaning |
|---|---|---|
| `Carmen.Herodotus.MAX_HISTORY` | `1000` | Records kept per history. `0` disables recording. |
| `Carmen.Herodotus.LOCK` | `False` | Guard non-overwriting moves with a destination sidecar lock. |

An `OperationHistory` reads this setting from Runtime when it is created. Changing the setting later does not affect an existing history. An explicit `OperationHistory(max_records=...)` overrides it. See [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html).

With `max_records=0`, `record()` still returns the record and the sequence still increases, but nothing is kept.

### Advisory file locks

`FileLock(path, timeout=None)` locks the supplied sidecar path. `acquire()`
returns `False` on timeout and raises for other OS errors; `release()` releases it. A `with` block calls
both automatically; check the returned lock's `acquired` flag before acting,
because entry can time out. Herodotus uses `<destination>.lock` and waits
without a timeout for a non-overwriting move when `lock=True`. Ovid uses the
same sidecar naming for its optionally locked operations.

Locks are advisory: processes that do not participate can still modify the
target, and locks may be unreliable on some network filesystems. Sidecars are
left in place after release because deleting one can race with waiters.

## Implementation details and limitations

### Atomicity and races

- **`move` without `overwrite`** checks that the destination does not exist and then moves, so another process can create the destination in between. Optional locking coordinates participating callers but there is no atomic exclusive move.
- **`move`** uses `os.replace` on one filesystem. Across filesystems (`EXDEV`), files are copied to a temporary file in the destination directory, replaced into place, and then deleted at the source. Directories use `shutil.move`. The whole cross-filesystem move is not atomic.
- **`copy` of a file without `overwrite`** creates the destination exclusively, so it cannot replace a file created in between. If the copy fails part-way, the partial destination is deleted.
- **`copy` of a file with `overwrite`** copies to a temporary file in the destination directory and replaces the destination only after copying succeeds.
- **`copy` of a directory** (`recursive=True`) has no rollback. A failure part-way leaves what was already copied.
- **`make_dir`, `remove_*`** are single OS calls. `remove_file` first reads the entry type so it can refuse a directory, which leaves a small window before the removal.
- History is protected by a thread lock, and a shared `Livy` serializes its own log writes and last-failure updates. Filesystem operations are coordinated only when the relevant advisory sidecar lock is enabled and all writers participate.

### Destinations and directories

- A destination is always the exact target path. An existing directory is never treated as a parent folder, so `copy("a.txt", "dir")` and `move("a.txt", "dir", overwrite=True)` fail with `WRONG_TYPE`. Pass `dir/a.txt` instead.
- `move` with `overwrite=True` never replaces a directory.
- `copy(..., recursive=True, overwrite=True)` merges into an existing destination directory and replaces files of the same name. Without `overwrite`, an existing destination directory is `ALREADY_EXISTS`.
- Copying or moving a directory into itself is an expected failure (`OTHER_ERROR`), checked with `os.path.realpath`.
- A non-empty directory given to `remove_dir` without `recursive` fails as `NOT_EMPTY`.

### Symlinks

- `remove_file` removes the link itself, not its target, including links to directories.
- `remove_dir(recursive=True)` refuses a symlink at the top level (`OTHER_ERROR`) and does not follow it.
- `exists`, `is_file`, `is_dir` and `stat` follow symlinks. A dangling link has `exists()` false, `is_symlink()` true, and `stat()` `None` (recorded as `NOT_FOUND`).
- `move` moves a dangling link as a link. `copy` follows symlinks and fails for a dangling source.
- Whether a recursive `find` follows symlinked directories depends on the Python version's `pathlib`.
- Symlink tests are skipped where symlinks are not available.

### Discovery

- `find` returns files and directories. It first checks that the base is an existing directory, because older glob implementations return nothing instead of an error for a bad base.
- `find` patterns must be relative. An absolute pattern raises `ValueError`.
- Results are sorted as `Path` objects, so ordering is case-sensitive on POSIX.
- Returned paths carry the `root` prefix. If `root` is relative, they are relative too.
- Predicates catch the same errors as other operations. On some Python versions `Path.exists` and its relatives can raise `PermissionError`; Herodotus returns `False` and records `DENIED` without reporting to Livy.

### History and diagnostics

- By default each instance has its own history. Sharing is explicit.
- An embedded NUL character in a path raises `ValueError` from the OS call for every operation except the predicates, which return `False`. These calls are not recorded, because the error is treated as invalid input.
- Records hold the path and error text, so they can reveal file names. They never hold content.
- Nothing is persisted. Writing history to disk is a caller decision.
- Without a Livy, failures appear only in history. No log files are created and no warning is raised.

### Platforms

- Tested in CI on the latest Ubuntu, Windows and macOS with Python 3.10 to 3.14. POSIX permission tests are skipped on Windows and when run as root.
- On Windows, removing, moving or replacing a file that is open elsewhere usually raises `PermissionError` and is recorded as `DENIED`.

## Examples

| Example | Shows |
|---|---|
| @ref herodotus_01_discovery.py "herodotus_01_discovery.py" | Predicates, `list_dir`, `find`, `stat` |
| @ref herodotus_02_mutation.py "herodotus_02_mutation.py" | Make, copy, move, and remove |
| @ref herodotus_03_history.py "herodotus_03_history.py" | Inspecting and filtering history |
| @ref herodotus_04_livy.py "herodotus_04_livy.py" | Injecting Livy and reading the last failure |

Sources are in `examples/python/carmen/herodotus/`. Each example cleans up after itself and runs without warnings.

## Tests

Tests live in `python/tests/Carmen/Herodotus/`:

| File | Covers |
|---|---|
| `test_carmen_herodotus_history.py` | Retention, ordering, filtering, thread safety, record types |
| `test_carmen_herodotus_herodotus.py` | Every operation on success and on each expected failure; arguments; `root`; recording |
| `test_carmen_herodotus_recording.py` | Exception classification and the internal recording helper |
| `test_carmen_herodotus_livy.py` | Livy levels, last failure, and behavior without Livy |
| `test_carmen_herodotus_environment.py` | Defaults, Runtime registration, snapshot and override rules |
| `test_carmen_herodotus_examples.py` | Runs each example with warnings as errors |

Run the Carmen tests with `python/scripts/Carmen/run_tests.bat` or `.sh`, or `python python/tools/Carmen/run_tests.py`. Extra arguments go to pytest, for example `-k herodotus`. Run the examples with `run_examples` and remove artifacts with `clean`, from the same folders.
