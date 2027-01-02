@addtogroup python_ovid
@anchor ovid

Ovid is the part of Carmen that writes and edits files. Its name recalls the
Roman poet Publius Ovidius Naso and his *Metamorphoses*, whose transformations
echo the component's changes to file contents. Every operation returns `True`
on success and `False` after an expected failure. `Ovid` is an object with an
optional `root`, a shared `OperationHistory`, an optional Livy category, and
default write settings.

Ovid is implemented in Python. The C++ implementation is planned. See [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html) for the conventions shared by all components.

## Constructing

Illustrative constructor usage; see @ref ovid_01_write.py "ovid_01_write.py" for a runnable example:

```python
from Auctor.Carmen.Ovid import Ovid

ovid = Ovid(root="data", history=None, livy=None,
            encoding=None, errors=None, atomic=None, create_parents=None,
            lock=None, lock_timeout=None)
```

| Argument | Meaning |
|---|---|
| `root` | Path context, as in [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html#paths). Not a sandbox. |
| `history` | An `OperationHistory` to record into. `None` creates a private one. |
| `livy` | A `Livy` (category `Carmen.Ovid`) or a `Category`. `None` disables diagnostics. |
| `encoding`, `errors` | Default text encoding and encode error policy. `None` uses the Runtime settings below. |
| `atomic` | Write through a temporary file and replace. `None` uses the Runtime setting. |
| `create_parents` | Create missing parent directories on write. `None` uses the Runtime setting. |
| `lock` | Enable advisory sidecar locking around appends and read-modify-write edits. `None` uses the Runtime setting. |
| `lock_timeout` | Seconds to wait for the lock. `None` uses the Runtime setting, which defaults to `5.0`; a Runtime value of `None` waits indefinitely. |

An unknown encoding or error-handler name raises `LookupError`, a wrong type raises `TypeError`. Ovid never creates or shuts down a Livy.

## Operations

| Method | Notes |
|---|---|
| `write_text(path, text, encoding=None, errors=None, overwrite=True)` | Encodes and writes `text` |
| `write_bytes(path, data, overwrite=True)` | `data` is `bytes`, `bytearray` or `memoryview` |
| `write_lines(path, lines, newline="\n", encoding=None, errors=None, overwrite=True)` | Joins with `newline` (`"\n"`, `"\r\n"` or `"\r"`). A final newline is added only when `lines` is not empty. |
| `append_text(path, text, encoding=None, errors=None)` | Creates the file if it is missing |
| `append_bytes(path, data)` | Creates the file if it is missing |
| `truncate(path, size=0)` | Shrinks or extends (with zero bytes) an existing file |
| `replace_text(path, old, new, count=-1, report=None)` | Read, edit in memory, write. `count=-1` replaces every match. |
| `insert_text(path, text, offset, report=None)` | `offset` is in characters; splitting a CRLF pair raises `ValueError` |
| `write_json`, `write_json_lines`, `write_yaml`, `write_xml` | Scriptor serialization helpers |
| `set_config_value`, `add_config_entry`, `remove_config_entry` | Preserve config source text and write through the same atomic path |

- Text is encoded as given, so line endings are never translated. A file read with [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html), edited in memory, and written back by Ovid changes only where the edit was made.
- `overwrite=False` makes an existing destination an expected failure (`ALREADY_EXISTS`). It does not check and then write: the destination is created exclusively, so a competing writer cannot be overwritten.
- A directory as the destination is `WRONG_TYPE`. A missing parent directory is `NOT_FOUND` unless `create_parents` is on.
- Invalid arguments raise `TypeError` or `ValueError` and are not recorded: wrong types, an empty `old` or edit `text`, a `count` of `0` or below `-1`, a negative `offset` or `size`, a `newline` other than the three above. A destination ending in `/` or `\` raises `ValueError`. An `insert_text` offset past the end or between the `\r` and `\n` of a CRLF pair raises `ValueError` after the file was read; the file is left untouched.

## Atomic writes

With `atomic=True` (the default) a write goes through a temporary file in the destination directory. The data is flushed and `fsync`ed, and then `os.replace` swaps it in. The temporary file is removed on any failure, so an existing file is never left half-written and no stray files remain.

- Permission bits of an existing file are kept on replace. Ownership and extended attributes are not.
- Existing hard links are also not preserved: replacement gives the path a new inode. Use `atomic=False` only when in-place modification, rather than atomic replacement, is required.
- A new file gets the default mode, so the umask applies as for any new file.
- A destination that is a symlink is written through: the link stays and its target is replaced.
- With `overwrite=False` the temporary file is hard-linked into place, which fails if the destination exists. A filesystem without hard links therefore reports a failure rather than falling back to a non-atomic write.
- If `os.replace` is not possible (for example on some network filesystems) the write returns `False`. Ovid never silently falls back to an in-place write.
- With `atomic=False` the file is written in place, which can leave a partial file after a failure.

Appends and `truncate` always work in place and are not atomic. Without locking, two writers racing on one file is last-writer-wins, but each atomic write is whole.

## Editing

`replace_text` and `insert_text` read the file, edit the text in memory, and write the result atomically.

- The file must exist and be readable. An edit never creates a file.
- `replace_text` with no match returns `False` and writes nothing, so content and modification time are untouched. The outcome is `NO_MATCH`, logged at `warning`, so it does not become Livy's last failure.
- The return value is a `bool`. The reason and the count (replacements made, or `1` for an insert) are in the history record. An optional `EditReport` argument receives the same `outcome` and `count`, and is filled in even when the history keeps nothing:

Illustrative report usage; see @ref ovid_02_edit.py "ovid_02_edit.py" for a runnable example:

```python
from Auctor.Carmen.Herodotus import EditReport

report = EditReport()
if not ovid.replace_text("notes.txt", "old", "new", report=report):
    print(report.outcome)        # for example OperationOutcome.NO_MATCH
```

- Edits decode the file strictly, whatever `errors` is set to. A lossy policy such as `"replace"` would silently corrupt the file on write-back, so an undecodable file is an `ENCODING_ERROR` failure and stays untouched. `errors="surrogateescape"` is symmetric and round-trips invalid bytes.
- Config helpers delegate the edit to `Scriptor.Config`, preserve unrelated source text, and write through the configured atomic path.

## Failures

| Cause | Outcome | Livy level |
|---|---|---|
| Missing file or parent directory | `NOT_FOUND` | `warning` |
| `replace_text` found nothing to replace | `NO_MATCH` | `warning` |
| A config key to set or remove was not found | `NO_MATCH` | `warning` |
| An advisory lock timed out | `LOCKED` | `warning` |
| Scriptor could not parse or serialize content, or YAML support is unavailable | `INVALID_CONTENT` | `error` |
| `overwrite=False` and the destination exists | `ALREADY_EXISTS` | `error` |
| Permission error | `DENIED` | `error` |
| A directory as the destination, or a path through a file | `WRONG_TYPE` (or `DENIED` on Windows) | `error` |
| A filesystem name or path is too long | `NAME_TOO_LONG` | `error` |
| A path that loops through symbolic links | `SYMLINK_LOOP` | `error` |
| Text that does not encode (or an edit target that does not decode) | `ENCODING_ERROR` | `error` |
| Any other `OSError`, such as a full disk | `OTHER_ERROR` | `error` |

`errors="replace"` or `"ignore"` turns an encode failure into a result, at the cost of the original characters.

## History

Every write and edit is recorded with the operation name, resolved path, outcome, and error text. `target` is always `None`. File contents are not stored as a separate field, but parser errors can include source excerpts. `Ovid` exposes `history`, `get_history()` and `get_last_operation()`. It has no `clear_history()`, because the history can be shared: clear through `Herodotus.clear_history()` or `history.clear()` on the object you own.

## Settings

| Key | Default | Meaning |
|---|---|---|
| `Carmen.Ovid.ENCODING` | `"utf-8"` | Default text encoding |
| `Carmen.Ovid.ERRORS` | `"strict"` | Default encode error policy |
| `Carmen.Ovid.ATOMIC` | `True` | Write through a temporary file and replace |
| `Carmen.Ovid.CREATE_PARENTS` | `False` | Create missing parent directories on write |
| `Carmen.Ovid.LOCK` | `False` | Lock appends and read-modify-write edits with a sidecar |
| `Carmen.Ovid.LOCK_TIMEOUT` | `5.0` | Seconds to wait for an advisory lock |

An instance reads these once when it is created. Constructor arguments override them, and per-call arguments override both.

## Composition with Cicero and Scriptor

Illustrative composition; see @ref ovid_03_config_roundtrip.py "ovid_03_config_roundtrip.py" for a runnable example:

```python
from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Ovid import Ovid
from Auctor.Scriptor.Config.JSON import set_value

text = Cicero(root="data").read_text("settings.json")
if text is not None:
    Ovid(root="data").write_text("settings.json", set_value(text, "retries", 5))
```

## Limitations

- Whole-file edits. Memory use equals file size.
- Locking is optional and advisory. Enable `lock=True` for appends, truncation, text edits, and config edits; ordinary writes do not acquire a lock. The sidecar (`<target>.lock`) remains after use to avoid races with waiters. Processes that ignore it are not stopped, and locking may be unreliable on network filesystems.
- Appends and `truncate` are not atomic, and `atomic=False` can leave a partial file.
- An atomic write needs permission to create files in the destination directory, not only to write the file.
- Tested in CI on the latest Ubuntu, Windows and macOS with Python 3.10 to 3.14.

Examples: [examples/python/carmen/ovid](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/carmen/ovid).
