@page carmen Carmen

Carmen moves information between the filesystem and memory. It does not interpret content: Scriptor parses and edits it in memory, Livy explains failures, and the application decides policy.

## Status

| Component | Responsibility | Python status |
|---|---|---|
| Herodotus | Discovery, mutation, and the history of Carmen operations | Implemented. See [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html). |
| Cicero | Reading files | Implemented. See [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html). |
| Ovid | Writing and editing files | Planned; the package namespace is a skeleton |

The C++ implementation is planned and will follow the same contract. Implementation order is Herodotus, then Cicero, then Ovid, because Cicero and Ovid use the history and recording helper that Herodotus defines.

`Auctor.Carmen` does not re-export the components yet. Import them from their own packages, for example `from Auctor.Carmen.Herodotus import Herodotus`.

## Shared conventions

These apply to every Carmen component. Herodotus and Cicero follow them today; Ovid will.

- **Classes, not functions.** Carmen has no module-level convenience functions and no hidden global state. Every instance takes `root`, `history` and `livy` explicitly.
- **`root` is context, not authorization.** `root / path` is plain `pathlib` composition. An absolute path replaces `root` and `..` is allowed. Carmen never restricts which files can be reached.
- **Expected failures are values.** A read returns `None`, discovery returns an empty list, a mutation returns `False`, and a predicate answers `False` as a normal answer. Invalid arguments raise `TypeError` or `ValueError`. Unexpected exceptions propagate. See [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html).
- **Every attempt is recorded.** A shared `OperationHistory` records the operation, resolved path, outcome, and error text of each attempt, successful or not. File content is never recorded.
- **Herodotus owns the history.** Only Herodotus can clear an `OperationHistory` (`clear_history()`), because the history may be shared. Cicero and Ovid expose `history`, `get_history()` and `get_last_operation()` but no way to clear it; the owner of the history object can call `history.clear()`.
- **Diagnostics are injected.** Carmen reports failures to a `Livy` or `Category` supplied by the caller, using the category `Carmen.<Component>`. It never creates or initializes a Livy, so without one nothing is logged and no warning is raised.
- **No parsing.** Carmen moves text and bytes. Composition with Scriptor is the caller's job.
- **Settings are snapshots.** Defaults live under `Carmen.<Component>` in Runtime and are read when an object is created. Constructor arguments override them.

### Why a missing target is only a warning

`NOT_FOUND` is reported to Livy at `warning`. Livy only sets its last failure for `error`, so a missing file does not become the "last failure". Every other expected failure is an `error`. History records both, so no information is lost. Predicates such as `exists` never log.

## Operation outcomes

The simple return value says whether an operation worked. `OperationOutcome` in the history record says why. It is defined in Herodotus and shared by all of Carmen. See [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) for the outcome table.

## Typical flow

Ovid is not available yet. Until then, a caller writes with the standard library, and reads with Cicero. Herodotus handles the rest. Sharing one history gives one timeline:

```python
from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import Herodotus, OperationHistory
from Auctor.Livy import Livy

history = OperationHistory()
with Livy("App", path="logs") as livy:
    herodotus = Herodotus(root="data", history=history, livy=livy)
    cicero = Cicero(root="data", history=history, livy=livy)
    if herodotus.make_dir("backup") and herodotus.copy("config.json", "backup/config.json"):
        text = cicero.read_text("backup/config.json")  # None after an expected failure
    for record in history.failures():
        print(record.component, record.operation, record.outcome.value)
```

## Known limitations

These are current properties of the Python implementation. [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) explains each one in its "Implementation details and limitations" section.

- Operations are not atomic across multiple steps. `move` without `overwrite` has a check-then-act race, an in-place `copy` with `overwrite` can leave a partial file, and a recursive `copy` has no rollback.
- Only the history is thread-safe. There is no file locking or cross-process coordination.
- `root` gives no containment. This is intended and will not change.
- History is in memory, bounded, and per instance unless shared. It is not persisted.
- Invalid-argument errors are not recorded in history.
- Tests have been run on Linux with Python 3.14 only. They are written to pass on Windows and on Python 3.10 and newer, but that has not been verified.

## Not yet implemented

- Ovid writes and edits.
- File locking, history persistence, directory watching, encoding detection, and streaming reads of very large files.
- Convenience readers and writers that call Scriptor, such as reading JSON. (`Cicero.open_lines` is the one exception: it returns a Scriptor `LineReader`.)
- Runtime lifecycle management of Carmen objects. Runtime only supplies defaults today.
- The C++ implementation.

## Tooling

| Task | Script (`python/scripts/Carmen/`) | Tool (`python/tools/Carmen/`) |
|---|---|---|
| Run tests | `run_tests.bat`, `run_tests.sh` | `run_tests.py` |
| Run examples | `run_examples.bat`, `run_examples.sh` | `run_examples.py` |
| Clean artifacts | `clean.bat`, `clean.sh` | `clean.py` |

Carmen has one test runner and one example runner for the whole package. Tests are in `python/tests/Carmen/` and examples in `examples/python/carmen/`. Carmen is also included in the aggregate `run_tests`, `run_all_examples` and `clean` tools.
