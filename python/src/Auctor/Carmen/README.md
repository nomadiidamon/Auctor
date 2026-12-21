@addtogroup python_carmen
@anchor carmen_readme

Carmen moves information between the filesystem and memory. It does not interpret content; Scriptor does that in memory, and Livy explains failures.

## Contents

| Name | Status | Purpose |
|---|---|---|
| `Herodotus` | Implemented | Discovery (`exists`, `list_dir`, `find`, `stat`), mutation (`make_dir`, `remove_file`, `remove_dir`, `copy`, `move`) |
| `OperationHistory`, `OperationRecord`, `OperationOutcome`, `EditReport`, `FileInfo` | Implemented | The history of Carmen operations and the types it uses |
| `Cicero` | Implemented | Reading files (`read_text`, `read_bytes`, `read_chunk`, `open_lines`) |
| `Ovid` | Implemented | Writing and editing files (`write_text`, `write_bytes`, `write_lines`, `append_*`, `truncate`, `replace_text`, `insert_text`) |

## Quick start

```python
from Auctor.Carmen.Herodotus import Herodotus
from Auctor.Livy import Livy

with Livy("App", path="logs") as livy:
    herodotus = Herodotus(root="data", livy=livy)
    print(herodotus.list_dir("."))        # [] if "data" is missing
    print(herodotus.get_last_operation().outcome)
```

Expected failures return `False`, `None`, or an empty list, and every attempt is recorded in history. `root` is path context, not authorization.

## Documentation

- Overview and conventions: [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html)
- Herodotus reference, with edge cases and limitations: [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html)
- Cicero reference: [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html)
- Ovid reference: [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html)
- Examples: [examples/python/carmen](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/carmen)
- Tests: [python/tests/Carmen](https://github.com/nomadiidamon/Auctor/tree/main/python/tests/Carmen)

## Running the Carmen tests

```bash
python tools/Carmen/run_tests.py
```
