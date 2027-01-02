@addtogroup python_api
@anchor python_readme

# Auctor Utilities

Auctor Utilities is a standalone Python library for diagnostics, filesystem
operations, data processing, and terminal interaction. Start with the
ready-wired `Auctor` object for an application, or compose Livy, Carmen,
Scriptor, and Stylus as separate components. Auctor takes its name from the
Latin for "author" or "creator", reflecting its role as a foundation for
applications that create and work with information.

## Install

The distribution is named `auctor-utils`; import it as `Auctor`. Python 3.10 or
newer is required.

The 0.4.5 release on PyPI predates the ready-wired `Auctor` object used in the
examples below. Until the next release, install from a clone of the
[repository](https://github.com/nomadiidamon/Auctor) by running
`python -m pip install ./python` from its root.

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

Create and activate a virtual environment, then install the package inside it.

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

```python
from Auctor import __version__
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

| Task | Component |
|---|---|
| Read a file | `Auctor.cicero` / `Cicero` |
| Change a file or setting | `Auctor.ovid` / `Ovid` |
| Find, copy or move files | `Auctor.herodotus` / `Herodotus` |
| Parse JSON, YAML or XML | `Auctor.cicero` helper or Scriptor |
| Edit config text without losing comments | `Auctor.ovid.set_config_value` or `Scriptor.Config` |
| Log or inspect a failure | `Auctor.livy` / `Livy` |
| Show prompts or progress | Stylus |

## How failures work

Expected read failures return `None`; expected write failures return `False`.
Invalid arguments raise `TypeError` or `ValueError`. The outcome is also
recorded in shared history and, when logging is enabled, Livy.

This example continues from the quickstart above and uses its `Auctor` import:

```python
with Auctor(root="project") as auctor:
    missing = auctor.cicero.read_text("missing.txt")
    print(missing)  # None
    print(auctor.history.last().outcome.value)  # not_found
```

## Building from source

The repository's `project.ini` supplies the Python distribution metadata.
Update its version first, then synchronize `Auctor.__version__` and
`Doxyfile`'s `PROJECT_NUMBER`. Run `python tools/check_versions.py` from the
repository root to verify them. The pre-commit hook and release workflow run
the same check. Source distributions include a copy of `project.ini` so they
can be built independently of the repository.

## Documentation

The full documentation is published at [nomadiidamon.github.io/Auctor](https://nomadiidamon.github.io/Auctor/).

### Components

| Component | Purpose | Python status | Reference |
|---|---|---|---|
| Runtime | Package environment defaults and in-memory settings | Implemented | [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html) |
| Livy | Logging, categories, diagnostics, and last-failure tracking | Implemented | [Livy](https://nomadiidamon.github.io/Auctor/livy.html) |
| Carmen.Herodotus | Filesystem discovery, mutation, and operation history | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) |
| Carmen.Cicero | Reading files | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html) |
| Carmen.Ovid | Writing and editing files | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html) |
| Scriptor | In-memory JSON, configuration (JSON, INI, ENV), format detection, fenced-block conversion, and line reading | Implemented | [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html) |
| Stylus | Colors, TTY detection, prompts, and spinners | Implemented | [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html) |

### Project pages

| Page | Covers |
|---|---|
| [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) | Components, boundaries, repository layout, and implementation status |
| [Concepts](https://nomadiidamon.github.io/Auctor/concepts.html) | Language-independent design and cross-language API approach |
| [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html) | Failure values, programming errors, and diagnostic responsibilities |
| [Glossary](https://nomadiidamon.github.io/Auctor/glossary.html) | Project terms and shared meanings |
| [Task guides](https://nomadiidamon.github.io/Auctor/read_write_guide.html) | Read/write, config, diagnostics, sharing, locking, and application lifecycle |
| [Contributing](https://nomadiidamon.github.io/Auctor/contributing.html) | Development setup and contribution guidelines |
