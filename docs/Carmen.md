@addtogroup python_carmen
@anchor carmen

Carmen takes its name from the Latin for "song" or "poem": its components work
together like parts of a composition. Carmen moves information between the
filesystem and memory. Its format-aware helpers delegate parsing and editing to
Scriptor, Livy explains failures, and the application decides policy.

## Status

| Component | Responsibility | Python status |
|---|---|---|
| Herodotus | Discovery, mutation, and the history of Carmen operations | Implemented. See [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html). |
| Cicero | Reading files | Implemented. See [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html). |
| Ovid | Writing and editing files | Implemented. See [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html). |

The C++ implementation is planned and will follow the same contract. Implementation order was Herodotus, then Cicero, then Ovid, because Cicero and Ovid use the history and recording helper that Herodotus defines.

`Auctor.Carmen` re-exports `Cicero`, `Ovid`, `Herodotus` and `OperationHistory`, so `from Auctor.Carmen import Ovid` works. Settings classes and result types such as `OperationOutcome` and `EditReport` are imported from the component packages, for example `from Auctor.Carmen.Herodotus import EditReport`.

## Shared conventions

These apply to every Carmen component.

- **Classes, not functions.** Carmen has no module-level convenience functions and no hidden global state. Every instance takes `root`, `history` and `livy` explicitly.
- **`root` is context, not authorization.** `root / path` is plain `pathlib` composition. An absolute path replaces `root` and `..` is allowed. Carmen never restricts which files can be reached.
- **Expected failures are values.** A read returns `None`, discovery returns an empty list, a mutation returns `False`, and a predicate answers `False` as a normal answer. Invalid arguments raise `TypeError` or `ValueError`. Unexpected exceptions propagate. See [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html).
- **Operational attempts are recorded.** A shared `OperationHistory` records the operation, resolved path, outcome, and error text of each attempt, successful or not. Invalid arguments raise without a record. File contents are not stored as a separate field, but parser errors can include source excerpts.
- **Herodotus owns the history.** Only Herodotus can clear an `OperationHistory` (`clear_history()`), because the history may be shared. Cicero and Ovid expose `history`, `get_history()` and `get_last_operation()` but no way to clear it; the owner of the history object can call `history.clear()`.
- **Diagnostics are injected.** Carmen reports failures to a `Livy` or `Category` supplied by the caller, using the category `Carmen.<Component>`. It never creates or initializes a Livy, so without one nothing is logged and no warning is raised.
- **Scriptor handles formats.** Cicero and Ovid offer convenience wrappers around Scriptor; callers can also compose the text and byte operations directly.
- **Settings are snapshots.** Defaults live under `Carmen.<Component>` in Runtime and are read when an object is created. Constructor arguments override them.

### Why a missing target is only a warning

`NOT_FOUND`, `NO_MATCH`, and `LOCKED` are reported to Livy at `warning`. Livy only sets its last failure for `error`, so these do not become the "last failure". Other expected failures are errors. History records both, so no information is lost. Predicates such as `exists` never log.

## Operation outcomes

The simple return value says whether an operation worked. `OperationOutcome` in the history record says why. It is defined in Herodotus and shared by all of Carmen. See [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) for the outcome table.

## Typical flow

Cicero reads and Ovid writes. Herodotus handles the rest. Sharing one history gives one timeline. This illustrative composition combines patterns shown in @ref ovid_04_history.py "ovid_04_history.py" and @ref herodotus_04_livy.py "herodotus_04_livy.py":

```python
from Auctor.Carmen import Cicero, Herodotus, OperationHistory, Ovid
from Auctor.Livy import Livy

history = OperationHistory()
with Livy("App", path="logs") as livy:
    herodotus = Herodotus(root="data", history=history, livy=livy)
    cicero = Cicero(root="data", history=history, livy=livy)
    ovid = Ovid(root="data", history=history, livy=livy)
    if herodotus.make_dir("backup"):
        text = cicero.read_text("config.json")  # None after an expected failure
        if text is not None:
            ovid.write_text("backup/config.json", text, overwrite=False)
    for record in history.failures():
        print(record.component, record.operation, record.outcome.value)
```

## Known limitations

These are current properties of the Python implementation. [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) explains each one in its "Implementation details and limitations" section.

- Operations are not atomic across multiple steps. A recursive `copy` has no rollback. Ovid appends and `truncate` are in-place, and edits are guarded only when locking is enabled; see [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html).
- Locking is advisory. It coordinates participating Carmen callers but does not stop processes that ignore the sidecar lock, and may be unreliable on network filesystems. Sidecars remain in place to avoid races with waiters.
- `root` gives no containment. This is intended and will not change.
- History is in memory, bounded, and per instance unless shared. It is not persisted.
- Invalid-argument errors are not recorded in history.
- A filesystem name that is too long is `NAME_TOO_LONG`, and a path that loops through symbolic links is `SYMLINK_LOOP`.
- The suite runs in CI on the latest Ubuntu, Windows and macOS with Python 3.10 to 3.14.

## Outside the Python finalization scope

- History persistence, directory watching, encoding detection, and streaming reads of very large files are not implemented.
- Runtime lifecycle management of Carmen objects is delivered by the
  top-level `Auctor` object. It creates and owns Livy, the shared history,
  and the lazy Carmen components; Runtime itself remains defaults-only.
- The C++ implementation.

## Tooling

| Task | Script (`python/scripts/Carmen/`) | Tool (`python/tools/Carmen/`) |
|---|---|---|
| Run tests | `run_tests.bat`, `run_tests.sh` | `run_tests.py` |
| Run examples | `run_examples.bat`, `run_examples.sh` | `run_examples.py` |
| Clean artifacts | `clean.bat`, `clean.sh` | `clean.py` |

Carmen has one test runner and one example runner for the whole package. Tests are in `python/tests/Carmen/` and examples in `examples/python/carmen/`. Carmen is also included in the aggregate `run_tests`, `run_all_examples` and `clean` tools.
