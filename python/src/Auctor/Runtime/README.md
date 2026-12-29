@addtogroup python_runtime
@anchor runtime_readme

Runtime aggregates package environment defaults into an Auctor-owned in-memory mapping. It does not own other services; the `Auctor` object owns the lifecycle of Livy, the shared history and the Carmen components.

## Quick start

```python
from Auctor import initialize_auctor, shutdown_auctor
from Auctor.Runtime import get_auctor_environment, set_auctor_environment_value

initialize_auctor()
set_auctor_environment_value("Stylus.TTY.FORCE_COLOR", True)
print(get_auctor_environment("Stylus.TTY")["FORCE_COLOR"])
shutdown_auctor()
```

Examples:

- [runtime_initialize.py](https://github.com/nomadiidamon/Auctor/blob/main/examples/python/runtime/runtime_initialize.py)
- [runtime_environment.py](https://github.com/nomadiidamon/Auctor/blob/main/examples/python/runtime/runtime_environment.py)
- [Auctor environment defaults](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/auctor)

## Documentation

- Full reference: [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html)
- Architecture: [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html)
- Tests: [python/tests/Runtime](https://github.com/nomadiidamon/Auctor/tree/main/python/tests/Runtime)

## Running Runtime tests

```bash
python tools/Runtime/run_tests.py
```
