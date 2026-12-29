# Auctor Python Finalization Plan

Goal: turn the current Python library into something an outside project can install, import as one object, and use without reading the source.

This plan lists only work that is still open. Finished work is recorded in `CHANGELOG.md` under `[Unreleased]` and is removed from here once it is done.

Versioning: the current release is 0.4.5. Finishing this plan takes the package to 0.5.0, the finalized Python release. Releases between are 0.4.x patches for fixes, and 0.5.0 is cut once sections A and B are complete. Any later minor or patch updates are reserved for finalization before C++ development begins.

## Where things stand

Verified on Windows with Python 3.14: 1,165 tests pass (11 POSIX-only skips), all examples run, and `mypy` reports no findings.

| Area | What is there |
|---|---|
| Top-level `Auctor` | Exports `Auctor`, `__version__`, `EnvironmentDefaults`, Livy diagnostics, and Carmen history types. The ready-wired `Auctor` object owns one Runtime, Livy and OperationHistory, and borrows an injected Livy without changing it. |
| Runtime | A `Runtime` class plus one module-level instance. It gathers package defaults (Stylus.TTY and the three Carmen components) and keeps in-memory overrides. It does not create or own Livy, Carmen or Stylus objects. |
| Livy | Instance-based, thread-safe logging with categories and last-failure tracking. A caller creates and initializes it. |
| Carmen | `Herodotus` (discovery, mutation, history), `Cicero` (reads), `Ovid` (atomic writes and edits), with advisory locking and Scriptor-backed helpers. Each takes `root`, `history` and `livy` separately. |
| Scriptor | In-memory JSON, JSON Lines, JSON pointer and patch helpers, YAML (needs PyYAML), XML, `Config` get/set/add/remove for JSON, INI and ENV text, format detection, fenced-block conversion, and `LineReader`. Lua, Python and C++ are recognition only (`looks_like`). |
| Stylus | Colors, TTY detection, prompts, spinners. |
| Packaging and CI | `auctor-utils`, Python 3.10 or newer, no required dependencies, optional `yaml` extra, a `py.typed` marker, and `mypy` in the `dev` extra. `.github/workflows/tests.yml` runs the suite on every push and pull request (latest Ubuntu, Windows and macOS, Python 3.10 to 3.14, a run without PyYAML, a `mypy` job, and a C++ job that starts once `cpp/premake5.lua` exists). The publish workflow runs on tags and manual dispatch only. |

## A. Highest priority: verify correctness and platforms

These decide whether 0.5.0 can be trusted. Each new test should fail first, then be fixed or documented as an explicit decision.

### A1. Run CI and fix what it finds

- Push the branch and read the first `tests.yml` run. Nothing in the workflow has run on GitHub yet, so its results, the C++ skip path and the `All tests passed` job are unverified.
- Platform results so far: Windows (Python 3.11 and 3.14) and Ubuntu under WSL (Python 3.14) pass locally. macOS and Python 3.10, 3.12 and 3.13 are untested.
- Re-check the POSIX-only permission and symlink tests and Ovid's hard-link `overwrite=False` path on Linux and macOS. Fix what fails.
- Make the `All tests passed` job a required check.

### A2. Release edge-case sweep

One test per item:

- Empty and whitespace-only inputs for every Scriptor `parse_*` and `Config` function.
- CRLF, CR-only and mixed line endings through `Config`, `LineReader`, `Cicero.open_lines` and `Ovid.write_lines`.
- Unicode: BOM files with `utf-8` and `utf-8-sig`, non-BMP characters, and a file with invalid bytes under `strict`, `replace` and `surrogateescape`.
- Paths: relative with `root`, absolute with `root`, `..`, symlink loops, dangling symlinks, spaces and non-ASCII names.
- Large inputs: a file just under and just over `max_bytes`, and a history at `MAX_HISTORY`.
- Concurrency: two `Auctor` objects running at once, and concurrent use of a shared `OperationHistory`.
- INI and JSON `Config` edits: a value written by `set_value` or `add_entry` reads back unchanged, including `#`, `;`, quotes and leading whitespace. ENV already does.

### A3. Optional dependency and package check

- Confirm the `yaml` extra's error message is clear when PyYAML is missing, and that the base import never needs it. The no-PyYAML CI job covers the second half once it has run.
- Build the sdist and wheel, install them into a clean environment, import `Auctor`, and run the quickstart example. Confirm `py.typed` is in the wheel.

## B. High priority: finish the documentation

The reference pages should be approachable without prior knowledge of the design. The aim is that a new user can succeed from the README alone.

### B1. Reference clean-up

- Every public function and class has a docstring that says what it returns on success, what it returns on failure, and what it raises. Audit Carmen, Livy, Runtime and Stylus for gaps first, then Scriptor.
- Where a page says "planned" or "not yet implemented", either the item is finished by this plan or the sentence says plainly that it will not be done in the Python library.
- Keep the Windows and Python-version caveats in one place until the platform results in A1 remove them.

### B2. Documentation checks

- Run Doxygen and fix every warning. A local run still reports warnings.
- Verify PDF compilation and the updated deployment workflow in GitHub Actions.
- Every code block in the docs is covered by an example that runs in the example tests, or is marked as an excerpt.
- Have someone who has not seen the project follow the README and report where they got stuck.

## C. Lower priority: release polish

Do these last, ending with the version bump.

- **Lint and format:** choose one formatter and linter, add its configuration, and run it in CI.
- **Hooks:** confirm the pre-commit hooks in `scripts/hooks/` still match the final layout.
- **Versioning:** bump `__version__` and the Doxyfile `PROJECT_NUMBER` from 0.4.5 to 0.5.0, and move the `[Unreleased]` entries in `CHANGELOG.md` under 0.5.0. `tools/check_versions.py` verifies they match.
- **Release:** create the `v0.5.0` tag.

## Definition of done

- Version is 0.5.0 in `Auctor.__version__` and the Doxyfile, `CHANGELOG.md` has a 0.5.0 section, and the tag `v0.5.0` is created.
- Full test suite and every example pass in CI on Linux, Windows and macOS for Python 3.10 to 3.14, and the `mypy` job is green.
- The release edge-case sweep (A2) is covered by tests.
- The package builds, installs in a clean environment, and ships type information.
- Documentation passes the Doxygen run with no warnings, and a first-time reader can complete the README quickstart.
- No page describes a Python feature as planned unless it says plainly that it is outside this library.

Out of scope for this plan: the C++ implementation, streaming reads of very large files, directory watching, encoding detection, history persistence, and any sandboxing or authorization in `root`.
