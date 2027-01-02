@page contributing Contributing Guidelines

## Introduction

Thank you for your interest in contributing! This document outlines the guidelines and best practices for contributing to this project, which currently provides a Python implementation. A C++ implementation is not yet available.

### Code of Conduct

All contributors are expected to follow our [Code of Conduct](https://nomadiidamon.github.io/Auctor/code_of_conduct.html).

## Repository Model

This repository separates **implementation** from **shared semantics and concepts**:

- **Shared concepts and semantics** live in [`docs/Concepts.md`](https://nomadiidamon.github.io/Auctor/concepts.html) and [`docs/Semantics.md`](https://nomadiidamon.github.io/Auctor/semantics.html). They define what the project is and the behavior every implementation must uphold.
- **Implementations** live in independent trees, each with its own idiomatic tooling:
  - [`cpp/`](https://github.com/nomadiidamon/Auctor/tree/main/cpp) - not yet implemented.
  - [`python/`](https://github.com/nomadiidamon/Auctor/tree/main/python) - packaged with [`python/pyproject.toml`](https://github.com/nomadiidamon/Auctor/blob/main/python/pyproject.toml); source is under `python/src/` and tests under `python/tests/`.
- **Examples** mirror the language split under [`examples/`](https://github.com/nomadiidamon/Auctor/tree/main/examples). Register each runnable example in `docs/Examples.dox` so Doxygen publishes it without indexing it as implementation source. Example filenames must be unique within `examples/`.

See [`docs/Architecture.md`](https://nomadiidamon.github.io/Auctor/architecture.html) for the full layout.

### Ground Rules

- A change to behavior starts in [`docs/Semantics.md`](https://nomadiidamon.github.io/Auctor/semantics.html) (or [`docs/Concepts.md`](https://nomadiidamon.github.io/Auctor/concepts.html)), then is applied to every implementation. If you only touch one language, say so in your PR and open a follow-up issue for the other.
- Do not introduce cross-language build dependencies. Each language keeps its native tooling.
- Keep docs and examples in the matching language subtree.

## Getting Started

1. **Fork the Repository** using the "Fork" button on the repository page.
2. **Clone Your Fork**:
```bash
git clone --recursive https://github.com/<your-user>/<repo-name> <desiredLocation>
```
3. **Set Up the Development Environment** for the language(s) you are working on (see below).
4. **Create a Branch** with a descriptive name for your feature or fix.
5. **Make Changes** following the coding standards and naming conventions below.
6. **Test Your Changes**: run existing tests and add new ones where needed.
7. **Commit** with clear, concise messages in small, focused commits.
8. **Push** to your fork.
9. **Open a Pull Request** describing the problem, the solution, and which implementations are affected.
10. **Address Feedback**: maintainers may request changes. Be open to feedback and responsive.
11. **Merge**: once approved, a maintainer will merge your changes.

## Development Setup

### C++

Not yet implemented.

### Python

Python 3.10 or newer is required. From the repository root, create a virtual environment in `python/`, then activate it:

```bash
cd python
python -m venv .venv
```

Activate the environment using the command for your shell:

```text
Windows PowerShell: .\.venv\Scripts\Activate.ps1
Windows Command Prompt: .venv\Scripts\activate.bat
macOS/Linux: source .venv/bin/activate
```

With the environment active and the working directory still set to `python/`, install the package and its development dependency, then run the test suite:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The `dev` extra installs pytest, chardet, PyYAML, mypy and Ruff. These commands
use the package's configured test discovery.

### Lint and format

[Ruff](https://docs.astral.sh/ruff/) is the formatter and linter; its settings
are in `ruff.toml`. From the repository root:

```sh
python tools/lint.py          # list the files that need adjustment
python tools/lint.py --fix    # fix them in place
```

Both accept specific files or folders. `--check` is the default.

### Pre-commit hooks and shared tasks

Install the hooks once with `scripts/InstallHooks.bat` (Windows) or
`sh scripts/install-hooks.sh` (macOS/Linux), and run the installer again after
the hooks change. They reject merge conflict markers, non-UTF-8 files, version
mismatches, test failures and lint findings. Set `SKIP_TESTS=1` or `SKIP_LINT=1`
to bypass the last two.

The hooks and GitHub workflows share their commands through `tools/tasks.py`;
run `python tools/tasks.py --help` to list them. Change a command there so that
local and CI runs stay the same.

### Generate Python documentation

Install Doxygen and make sure `doxygen` is on your PATH. From the repository
root, run:

```sh
python tools/GenerateDocumentation.py
```

The script uses the project's Doxyfile and writes the generated HTML and LaTeX
to `docs/generated/`. Open `docs/generated/html/index.html` to view the site.
Links to the published documentation are rewritten to the matching local pages,
so browsing stays within your build.
To remove its generated files, run:

```sh
python tools/RemoveGeneratedDocumentation.py
```

Cleanup preserves untracked files and refuses to remove generated files that
have been modified. The source templates in `docs/html/` are never removed.
The documentation deployment workflow runs Doxygen 1.16.1 directly, checks source
encoding, and runs the documentation tests before publishing HTML and a PDF.
Doxygen warnings are shown in the workflow logs without failing the build.

## Naming Conventions

### C++

- Snake_Case/snake_case/snake_Case is fine for private member or local variables.
- camelCase is fine for public member or local variables, although `Name` is preferred to something like `myName`.
- Functions should always be PascalCase - `DoThing()` - unless it is a variant - `DoThing_Internal()` - in which case Snake_Case is fine.

Examples:
- Class member variables (private): `m_name`, `m_array`, etc.
- Class member variables (public): `Name`, `myName`, `Length`, `applicationConfig`, etc.
- Class functions (private): `DoThing()`, `DoThing_Internal()`, etc.
- Class functions (public): `DoThing()`, `DoThingAgain()`, etc.
- Class static variables (private): `s_name`, `s_array`, etc.
- Class static variables (public): `sName`, `sArray`, etc.
- Boolean values: `bHasAccess`, `b_Access`, etc.

### Python

Follow [PEP 8](https://peps.python.org/pep-0008/):

- Modules and packages: `lower_snake_case` (short, no hyphens).
- Classes and exceptions: `PascalCase` (`CapWords`).
- Functions, methods, variables, and arguments: `snake_case`.
- Constants: `UPPER_SNAKE_CASE`.
- Non-public members and helpers: single leading underscore (`_internal_value`, `_do_thing()`).
- Name-mangled attributes: double leading underscore only when truly needed.
- Booleans: read as predicates (`is_valid`, `has_access`).
- Add type hints to public APIs and docstrings to public modules, classes, and functions.

### Cross-Language Parity

Equivalent public concepts should be recognizably the same across implementations (e.g. C++ `DoThing()` corresponds to Python `do_thing()`). Each language uses its own conventions rather than copying the other's.

## Coding Standards

- Follow the existing style of the language tree you are editing.
- Use clear, descriptive names.
- Comment only where the code cannot explain itself, such as complex logic or non-obvious constraints.
- Keep code modular and reusable; avoid duplication.
- Write unit tests for new features and bug fixes in each affected implementation.
- Ensure behavior matches [`docs/Semantics.md`](https://nomadiidamon.github.io/Auctor/semantics.html).
- Update docs and examples when public behavior changes.
