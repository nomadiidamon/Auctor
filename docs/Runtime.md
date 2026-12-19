@page runtime Runtime

Runtime coordinates Auctor-wide settings and, as more services are implemented, their lifecycle. The current Python implementation aggregates namespaced package defaults into an Auctor-owned in-memory mapping. It does not write to process-global `os.environ`.

## Package defaults

`Auctor.EnvironmentDefaults` is the root declaration type for subpackage settings. Each package contributes an instance through an exported child class with a namespace and local defaults. Runtime uses an explicit provider catalog, so declarations do not depend on import-time registration.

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

Current precedence is package defaults, then in-memory overrides. Scriptor.Config is planned to inspect and update configuration content in memory, but it will not load files, persist results, or establish precedence. A caller may use Carmen or another I/O layer to supply content, pass it through Scriptor, and decide whether to replace the external source with the returned content.

Runtime does not currently manage file-based overrides or persistence.

## Current scope

Runtime currently manages package environment defaults only. The default providers are `Stylus.TTY`, `Carmen.Herodotus` (`MAX_HISTORY`), `Carmen.Cicero` (`ENCODING`, `ERRORS`) and `Carmen.Ovid` (`ENCODING`, `ERRORS`, `ATOMIC`, `CREATE_PARENTS`). Runtime does not yet initialize Livy, Herodotus, Cicero, Ovid, or other lifecycle-managed services; those objects are created and owned by the caller. See [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) for broader Auctor status.

## Examples

| Example | Shows |
|---|---|
| @ref runtime_initialize.py "runtime_initialize.py" | Explicit Auctor initialization and shutdown |
| @ref runtime_environment.py "runtime_environment.py" | Reading and overriding Auctor-owned settings |

Sources are in `examples/python/runtime/`.

The root `EnvironmentDefaults` examples are in `examples/python/auctor/`.

## Tests

Runtime aggregation and override tests live in `python/tests/Runtime/`. Run them with `python/scripts/Runtime/run_tests.bat` or `.sh`, or `python python/tools/Runtime/run_tests.py`.
