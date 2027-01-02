@page read_write_guide Auctor Guides

@anchor guide_read_write
## Read and write files safely

Use `Cicero` to read all-or-nothing and `Ovid` to write atomically.
`Cicero.read_text()` returns `None` after an expected read failure; `Ovid.write_text()` returns `True` or `False`.

Illustrative snippet; see @ref guide_read_write.py "guide_read_write.py" for the runnable example:

```python
from Auctor import Auctor

with Auctor(root="project") as auctor:
    text = auctor.cicero.read_text("notes.txt")
    if text is not None:
        auctor.ovid.write_text("backup.txt", text)
```

Runnable example: @ref guide_read_write.py "guide_read_write.py".

@anchor guide_edit_config
## Edit config files without losing comments

Use `Auctor.ovid.set_config_value()` or `Scriptor.Config` for source-preserving
edits. JSON, INI and ENV edits keep unrelated text, comments and line endings
where the format implementation can preserve them.

Illustrative snippet; see @ref guide_edit_config.py "guide_edit_config.py" for the runnable example:

```python
if not auctor.ovid.set_config_value("settings.ini", "retries", "5", section="server"):
    print(auctor.history.last().outcome.value)
```

Runnable example: @ref guide_edit_config.py "guide_edit_config.py".

@anchor guide_diagnose
## Find out why something failed

An operation's simple return value is the public result. `OperationHistory`
records the outcome and exception text; Livy records log messages and the last
failure for `error` and `exception` calls.

Illustrative snippet; @ref guide_diagnose_failure.py "guide_diagnose_failure.py" prints the history error instead of querying Livy:

```python
missing = auctor.cicero.read_text("missing.txt")
if missing is None:
    print(auctor.history.last().outcome.value)
    print(auctor.livy.get_last_failure())
```

Runnable example: @ref guide_diagnose_failure.py "guide_diagnose_failure.py".

@anchor guide_shared_history
## Share history and logs across components

Pass the same `Livy` and `OperationHistory` to Cicero, Ovid and Herodotus.
The top-level `Auctor` object creates this shared infrastructure automatically.

Illustrative snippet; see @ref guide_shared_history.py "guide_shared_history.py" for the runnable example:

```python
from Auctor import Auctor

with Auctor(root="project") as auctor:
    auctor.herodotus.make_dir("archive")
    auctor.ovid.write_text("archive/data.txt", "saved")
    text = auctor.cicero.read_text("archive/data.txt")
    print([record.operation for record in auctor.history.entries()])
```

Runnable example: @ref guide_shared_history.py "guide_shared_history.py".

@anchor guide_file_locking
## Use file locking

Locking is optional and advisory. Enable Ovid locking for appends and
read-modify-write edits. A sidecar named `<target>.lock` remains after use.
Processes that ignore the lock are not stopped.

Illustrative snippet; see @ref guide_file_locking.py "guide_file_locking.py" for the runnable example:

```python
with Auctor(root="project", environment_overrides={
    "Carmen.Ovid.LOCK": True,
    "Carmen.Ovid.LOCK_TIMEOUT": 5.0,
}) as auctor:
    auctor.ovid.append_text("queue.txt", "one\n")
```

Runnable example: @ref guide_file_locking.py "guide_file_locking.py".

@anchor guide_larger_application
## Use Auctor from a larger application

Create one `Auctor` in application startup, use it through the application
lifetimes, and stop it explicitly or through a context manager. Constructor
settings are snapshots; components keep the values captured at construction.

Illustrative snippet; see @ref guide_larger_application.py "guide_larger_application.py" for the runnable example:

```python
from Auctor import Auctor

auctor = Auctor(
    root="project",
    log_path="logs/auctor.log",
    environment_overrides={"Carmen.Ovid.LOCK": True},
)
try:
    if not auctor.start():
        raise RuntimeError(auctor.last_failure.message)
    auctor.ovid.write_text("status.txt", "ready")
finally:
    auctor.stop()
```

Runnable example: @ref guide_larger_application.py "guide_larger_application.py".
