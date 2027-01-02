Auctor, from the Latin for "author" or "creator", is a standalone utility
library for diagnostics, filesystem operations, data processing, and terminal
interaction. The name reflects its role as a foundation for applications that
create and work with information.

Use one ready-wired `Auctor` object for normal applications, or compose its Livy, Carmen, Scriptor, and Stylus
components independently.

Auctor was developed by extracting common logic from [Domus-AI](https://github.com/nomadiidamon/Domus-AI), but it has no dependency on that project or its application-specific policies.

## Install

Python 3.10 or newer is required. The distribution is `auctor-utils`; Python
imports it as `Auctor`.

The 0.4.5 release on PyPI predates the ready-wired `Auctor` object used in the
examples below. Until the next release, install from a clone of this repository
by running `python -m pip install ./python` from its root.

### Windows

```powershell
py -m pip install --upgrade pip
py -m pip install auctor-utils
```

### Linux

```sh
python3 -m pip install --upgrade pip
python3 -m pip install auctor-utils
```

### macOS

```sh
python3 -m pip install --upgrade pip
python3 -m pip install auctor-utils
```

### Use an environment instead of a system-wide install

Windows PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install auctor-utils
```

Windows Command Prompt:

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install auctor-utils
```

Linux and macOS:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install auctor-utils
```

## Quickstart

```python
from Auctor import Auctor

with Auctor(root="project", log_path="auctor.log") as auctor:
    text = auctor.cicero.read_text("config.json")
    auctor.ovid.write_text("out.txt", "hello")
    auctor.livy.info("done")
    print(auctor.history.last())
```

## Which component do I use?

| Task | Start with |
|---|---|
| Read or inspect a file | `Auctor.cicero` or `Cicero` |
| Write or edit a file | `Auctor.ovid` or `Ovid` |
| Find or move files and inspect history | `Auctor.herodotus` or `Herodotus` |
| Change a JSON, INI or ENV setting | `Auctor.ovid` config helpers or `Scriptor.Config` |
| Parse JSON, YAML or XML | `Auctor.cicero` wrappers or Scriptor |
| Log a failure | `Auctor.livy` or `Livy` / `Category` |
| Show terminal progress or prompts | Stylus |

## How failures work

Reads return `None`, writes return `False`, and invalid arguments raise
`TypeError` or `ValueError`. The reason is retained in `Auctor.history` and may
also be logged through `Auctor.livy`.

```python
from Auctor import Auctor

with Auctor(root="project") as auctor:
    missing = auctor.cicero.read_text("missing.txt")
    print(missing)  # None
    print(auctor.history.last().outcome.value)  # not_found
```

## Documentation

- [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html): components, submodules, boundaries, repository layout, and implementation status.
- [Concepts](https://nomadiidamon.github.io/Auctor/concepts.html): language-independent design and cross-language API approach.
- [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html): expected failure values, programming errors, and diagnostic responsibilities.
- [Task guides](https://nomadiidamon.github.io/Auctor/read_write_guide.html): focused read/write, config, diagnostics, sharing, locking, and application-lifecycle examples.
- [Glossary](https://nomadiidamon.github.io/Auctor/glossary.html): meanings for root, history, outcome, category, snapshot, expected failure, and programming error.
- [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html): package environment defaults and Runtime settings.
- [Livy](https://nomadiidamon.github.io/Auctor/livy.html): Python logging and diagnostics reference.
- [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html): filesystem component overview, shared conventions, and status.
- [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html): Python filesystem discovery, mutation, and operation history reference.
- [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html): Python in-memory parsing, serialization, configuration, fence, and line reader reference.
- [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html): Python terminal utility reference.

## Project status

The Python package is the current implementation. Livy, Carmen, Scriptor,
Stylus, Runtime and the top-level `Auctor` object are implemented. The `cpp/`
directory is reserved for the later C++ implementation and is currently empty.
See [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) for
component status.

## Python

The current Python package requires Python 3.10 or newer.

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
