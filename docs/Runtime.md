@addtogroup python_runtime
@anchor runtime

Runtime coordinates Auctor-wide settings and, as more services are implemented, their lifecycle. The current Python implementation aggregates namespaced package defaults into an Auctor-owned in-memory mapping. It does not write to process-global `os.environ`.

## Package defaults

`Auctor.EnvironmentDefaults` is the root declaration type for subpackage settings. Each package contributes an instance through an exported child class with a namespace and local defaults. Runtime uses an explicit provider catalog, so declarations do not depend on import-time registration.

Illustrative defaults declaration; see @ref auctor_environment_defaults.py "auctor_environment_defaults.py" for a runnable example:

```python
from Auctor import EnvironmentDefaults

class TTYEnvironmentDefaults(EnvironmentDefaults):
    def __init__(self):
        super().__init__("Stylus.TTY", {"FORCE_COLOR": False})
```

Defaults are copied and exposed as read-only mappings. Runtime flattens them into dotted keys (`Stylus.TTY.FORCE_COLOR`) and rejects duplicate keys during aggregation.
### Examples

| Example | Shows |
|---|---|
| @ref auctor_environment_defaults.py "auctor_environment_defaults.py" | A package declaration with namespaced values |
| @ref auctor_environment_aggregate.py "auctor_environment_aggregate.py" | Aggregating defaults from separate packages |

Sources are in `examples/python/auctor/`.

## Runtime API

Illustrative Runtime calls; see @ref runtime_environment.py "runtime_environment.py" for a runnable example:

```python
from Auctor import initialize_auctor, shutdown_auctor
from Auctor.Runtime import get_auctor_environment, set_auctor_environment_value

initialize_auctor()
settings = get_auctor_environment("Stylus.TTY")
set_auctor_environment_value("Stylus.TTY.FORCE_COLOR", True)
print(get_auctor_environment("Stylus.TTY")["FORCE_COLOR"])
shutdown_auctor()
```

- `initialize_auctor(environment_overrides=None)` aggregates package defaults and applies any full-key in-memory overrides.
- `get_auctor_environment(namespace=None)` initializes defaults when needed and returns a read-only snapshot. With a namespace, the prefix is removed from returned keys.
- `set_auctor_environment_value(key, value)` and `update_auctor_environment(mapping)` update Auctor's in-memory values. Values must be scalar (`str`, `int`, `float`, `bool`, or `None`) and keys must be dotted names.
- `shutdown_auctor()` clears the current mapping; the next access gathers defaults again.
- `is_auctor_initialized()` reports whether the mapping is currently initialized.

The module-level wrappers and `Runtime` object methods use the same explicit snake_case names.

Updating Runtime settings affects snapshots requested afterward. Existing snapshots remain unchanged. A TTY instance takes its own namespace snapshot on construction. An `OperationHistory` likewise reads `Carmen.Herodotus.MAX_HISTORY` when it is created.

This captured behavior is intentional: changing or shutting down the module-level Runtime does not rewrite settings already held by a TTY, `OperationHistory`, Cicero, Ovid or Herodotus instance. An `Auctor` object with an own Runtime snapshot also keeps those component settings after Runtime shutdown.

## Overrides and persistence

Current precedence is package defaults, then in-memory overrides. Scriptor.Config
reads and edits configuration content in memory but does not load files,
persist results, or establish precedence. A caller may use Carmen to read or
write the external source and choose whether to apply the returned content.

Runtime does not currently manage file-based overrides or persistence.

## Current scope

Runtime manages package environment defaults and provides the module-level
settings API. The default providers are `Stylus.TTY`, `Carmen.Herodotus`
(`MAX_HISTORY`), `Carmen.Cicero` (`ENCODING`, `ERRORS`) and `Carmen.Ovid`
(`ENCODING`, `ERRORS`, `ATOMIC`, `CREATE_PARENTS`).

The `Auctor` object provides ready-wired lifecycle ownership. It creates one
Runtime, one Livy and one shared `OperationHistory`, then lazily creates
Cicero, Ovid and Herodotus with that shared infrastructure.

Illustrative Auctor usage; see @ref auctor_01_quickstart.py "auctor_01_quickstart.py" for a runnable example:

```python
from Auctor import Auctor

with Auctor(root="project", log_path="auctor.log") as auctor:
    text = auctor.cicero.read_text("config.json")
    auctor.ovid.write_text("out.txt", "hello")
    auctor.livy.info("done")
    print(auctor.history.last())
```

When you pass an existing `livy`, the `Auctor` object borrows it: `log_path` and
`enable_logging` are ignored, the Livy's own logging setting is never changed,
and `stop()` does not shut it down. Configure and close a shared Livy yourself.

## Examples

| Example | Shows |
|---|---|
| @ref runtime_initialize.py "runtime_initialize.py" | Explicit Auctor initialization and shutdown |
| @ref runtime_environment.py "runtime_environment.py" | Reading and overriding Auctor-owned settings |
| @ref auctor_01_quickstart.py "auctor_01_quickstart.py" | The ready-wired `Auctor` object |
| @ref auctor_02_shared_history.py "auctor_02_shared_history.py" | A shared history across Carmen components |

Sources are in `examples/python/runtime/`.

The root `EnvironmentDefaults` examples are in `examples/python/auctor/`.

## Tests

Runtime aggregation and override tests live in `python/tests/Runtime/`. Run them with `python/scripts/Runtime/run_tests.bat` or `.sh`, or `python python/tools/Runtime/run_tests.py`.
