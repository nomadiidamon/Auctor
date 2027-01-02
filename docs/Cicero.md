@addtogroup python_cicero
@anchor cicero

Cicero is the part of Carmen that reads files. Named for the Roman orator and
philosopher Marcus Tullius Cicero, it "speaks" file contents to the rest of the
application. A read is all-or-nothing: it returns the whole content, or `None`
after an expected failure. `Cicero` is an object with an optional `root`, a shared
`OperationHistory`, an optional Livy category, and default text settings.

Cicero is implemented in Python. The C++ implementation is planned. See [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html) for the conventions shared by all components.

## Constructing

Illustrative constructor usage; see @ref cicero_01_read_text.py "cicero_01_read_text.py" for a runnable example:

```python
from Auctor.Carmen.Cicero import Cicero

cicero = Cicero(root="data", history=None, livy=None, encoding=None, errors=None)
```

| Argument | Meaning |
|---|---|
| `root` | Path context, as in [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html#paths). Not a sandbox. |
| `history` | An `OperationHistory` to record into. `None` creates a private one. |
| `livy` | A `Livy` (category `Carmen.Cicero`) or a `Category`. `None` disables diagnostics. |
| `encoding`, `errors` | Default text decoding. `None` uses the Runtime settings below. |

An unknown encoding or error-handler name raises `LookupError`, a wrong type raises `TypeError`. Cicero never creates or shuts down a Livy.

## Operations

| Method | Returns | Failure value |
|---|---|---|
| `read_text(path, encoding=None, errors=None, max_bytes=None)` | `str` | `None` |
| `read_bytes(path, max_bytes=None)` | `bytes` | `None` |
| `read_chunk(path, offset, size)` | `bytes` | `None` |
| `open_lines(path, encoding=None, errors=None, max_bytes=None, keepends=True)` | `Auctor.Scriptor.Lines.LineReader` | `None` |
| `read_json`, `read_json_lines`, `read_yaml`, `read_xml` | Parsed Scriptor value | `default` or `None` |
| `read_config_value(path, key, section=None, default=None, format_hint=None)` | Config value | `default` |

- An empty file is `""` or `b""` (or an already exhausted `LineReader`), never `None`. Test with `is None`, not truthiness.
- Text is decoded from the raw bytes, so line endings are never translated. A UTF-8 BOM is kept unless the caller passes `encoding="utf-8-sig"`. Cicero does not guess encodings.
- `max_bytes` makes a larger file an expected failure (`TOO_LARGE`). A file is never truncated, so a partial read cannot be mistaken for a complete one. The check reads one byte past the limit and does not trust `stat`.
- `read_chunk` returns up to `size` bytes from `offset`. An offset at or past the end gives `b""`, not a failure.
- `open_lines` reads the whole file, then wraps the text in a `LineReader`, so reading lines cannot fail halfway. It is recorded as one `open_lines` operation. Lines split only on `\n`, `\r\n` and `\r`.
- Invalid arguments (wrong types, negative `offset`, `size` or `max_bytes`, a non-`bool` `keepends`) raise `TypeError` or `ValueError` and are not recorded.

## Failures

| Cause | Outcome | Livy level |
|---|---|---|
| Missing file or parent | `NOT_FOUND` | `warning` |
| Permission error | `DENIED` | `error` |
| A directory, or a path through a file | `WRONG_TYPE` (or `DENIED` on Windows) | `error` |
| Bytes that do not decode under the chosen `errors` policy | `ENCODING_ERROR` | `error` |
| File larger than `max_bytes` | `TOO_LARGE` | `error` |
| FIFO, device, or other non-regular file | `WRONG_TYPE` | `error` |
| A filesystem name or path is too long | `NAME_TOO_LONG` | `error` |
| A path that loops through symbolic links | `SYMLINK_LOOP` | `error` |
| Any other `OSError` | `OTHER_ERROR` | `error` |
| Scriptor parse failure in a wrapper | `INVALID_CONTENT` | `error` |

`errors="replace"` or `"ignore"` turns a decode failure into a result.

`read_json` returns `None` for valid JSON `null` as well as for a failure
when the default is `None`. Check `cicero.history.last().succeeded` immediately
after the read to distinguish them, or pass a distinct `default` for failures.
The YAML helper requires the `yaml` extra; a missing dependency is recorded as
`INVALID_CONTENT`.

## History

Every read is recorded with the operation name, resolved path, outcome and error text. File contents are not stored as a separate field, but parser errors can include source excerpts. `Cicero` exposes `history`, `get_history()` and `get_last_operation()`. It has no `clear_history()`, because the history can be shared by Herodotus, Ovid and other instances. Herodotus is the historian: clear through `Herodotus.clear_history()` or `history.clear()` on the object you own.

## Settings

| Key | Default | Meaning |
|---|---|---|
| `Carmen.Cicero.ENCODING` | `"utf-8"` | Default text encoding |
| `Carmen.Cicero.ERRORS` | `"strict"` | Default decode error policy |

An instance reads these once when it is created. Constructor arguments override them, and per-call arguments override both.

## Composition with Scriptor

Cicero's format-aware helpers delegate to Scriptor. Callers can also compose
the operations directly:

Illustrative composition; see @ref cicero_03_with_scriptor.py "cicero_03_with_scriptor.py" for a runnable example:

```python
from Auctor.Carmen.Cicero import Cicero
from Auctor.Scriptor.Config.JSON import get_value

text = Cicero(root="data").read_text("settings.json")
if text is not None:
    name = get_value(text, "name")
```

## Limitations

- Whole-file reads only. Memory use equals file size, and `max_bytes` bounds it. Streaming very large files is not implemented.
- FIFO, socket and device files are rejected before reading; symlinks to regular files are allowed. Only regular files are read.
- Reads are not locked. A file that changes during a read can give a mixed result.
- Tested in CI on the latest Ubuntu, Windows and macOS with Python 3.10 to 3.14.

Examples: [examples/python/carmen/cicero](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/carmen/cicero).
