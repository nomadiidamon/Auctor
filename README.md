@mainpage Auctor

Auctor: A standalone utility library for diagnostics, filesystem operations, data processing, and terminal interaction. It separates these responsibilities into components that can be used independently and is designed around a shared semantic contract for Python and C++ implementations

Auctor was developed by extracting common logic from [Domus-AI](https://github.com/nomadiidamon/Domus-AI), but it has no dependency on that project or its application-specific policies.

## Documentation

- [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html): components, submodules, boundaries, repository layout, and implementation status.
- [Concepts](https://nomadiidamon.github.io/Auctor/concepts.html): language-independent design and cross-language API approach.
- [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html): expected failure values, programming errors, and diagnostic responsibilities.
- [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html): package environment defaults and Runtime settings.
- [Livy](https://nomadiidamon.github.io/Auctor/livy.html): Python logging and diagnostics reference.
- [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html): filesystem component overview, shared conventions, and status.
- [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html): Python filesystem discovery, mutation, and operation history reference.
- [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html): Python in-memory parsing, serialization, configuration, fence, and line reader reference.
- [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html): Python terminal utility reference.

## Project status

The Python package is the current implementation. Livy, Carmen.Herodotus, Carmen.Cicero, Carmen.Ovid, Stylus Colors, Prompt, Spinner, TTY, and the top-level `Auctor` object are implemented. Runtime provides package environment-default aggregation and the `Auctor` object provides ready-wired lifecycle ownership; some Scriptor features remain planned or skeletal. The `cpp/` directory is reserved for the planned C++ implementation and is currently empty. See [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) for component status.

## Python

The current Python package requires Python 3.10 or newer. It is not yet published on PyPI.

Use the ready-wired `Auctor` object for normal applications:

```python
from Auctor import Auctor

with Auctor(root="project", log_path="auctor.log") as auctor:
    text = auctor.cicero.read_text("config.json")
    auctor.ovid.write_text("out.txt", "hello")
    auctor.livy.info("done")
    print(auctor.history.last())
```

For the development environment and test setup, see the Development Setup section of the [Contributing Guidelines](https://nomadiidamon.github.io/Auctor/contributing.html).

Examples are under `examples/python/`; component-specific references include their example and test locations. Auctor defaults examples are in [examples/python/auctor](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/auctor), and Runtime lifecycle/settings examples are in [examples/python/runtime](https://github.com/nomadiidamon/Auctor/tree/main/examples/python/runtime).

See [CONTRIBUTING](https://nomadiidamon.github.io/Auctor/contributing.html) for development guidance.
