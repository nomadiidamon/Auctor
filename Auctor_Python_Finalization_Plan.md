# Auctor Python Finalization Plan

Goal: turn the current Python library into something an outside project can install, import as one object, and use without reading the source.

This plan lists only work that is still open. Finished work is recorded in `CHANGELOG.md` under `[Unreleased]` and is removed from here once it is done.

Versioning: the current release is 0.4.5. Finishing this plan takes the package to 0.5.0, the finalized Python release. Releases between are 0.4.x patches for fixes, and 0.5.0 is cut once sections A and B are complete. Any later minor or patch updates are reserved for finalization before C++ development begins.

## Where things stand

CI passes on the latest Ubuntu, Windows and macOS with Python 3.10 to 3.14, including a run without PyYAML and a `mypy` job. Locally on Windows with Python 3.14, 1,239 tests pass (13 skips for POSIX-only behavior) and all examples run. The built wheel and sdist install into a clean environment and run the quickstart.

| Area | What is there |
|---|---|
| Top-level `Auctor` | Exports `Auctor`, `__version__`, `EnvironmentDefaults`, Livy diagnostics, and Carmen history types. The ready-wired `Auctor` object owns one Runtime, Livy and OperationHistory, and borrows an injected Livy without changing it. |
| Runtime | A `Runtime` class plus one module-level instance. It gathers package defaults (Stylus.TTY and the three Carmen components) and keeps in-memory overrides. It does not create or own Livy, Carmen or Stylus objects. |
| Livy | Instance-based, thread-safe logging with categories and last-failure tracking. A caller creates and initializes it. |
| Carmen | `Herodotus` (discovery, mutation, history), `Cicero` (reads), `Ovid` (atomic writes and edits), with advisory locking and Scriptor-backed helpers. Each takes `root`, `history` and `livy` separately. |
| Scriptor | In-memory JSON, JSON Lines, JSON pointer and patch helpers, YAML (needs PyYAML), XML, `Config` get/set/add/remove for JSON, INI and ENV text, format detection, fenced-block conversion, and `LineReader`. Lua, Python and C++ are recognition only (`looks_like`). |
| Stylus | Colors, TTY detection, prompts, spinners. |
| Packaging and CI | `auctor-utils`, Python 3.10 or newer, no required dependencies, optional `yaml` extra, a `py.typed` marker, and `mypy` in the `dev` extra. `.github/workflows/tests.yml` runs the suite on every push and pull request (latest Ubuntu, Windows and macOS, Python 3.10 to 3.14, a run without PyYAML, a `mypy` job, and a C++ job that starts once `cpp/premake5.lua` exists). The publish workflow runs on tags and manual dispatch only. |

## A. Highest priority: lock in the verified state

### A1. Require the CI result

- Make the `All tests passed` job a required check in the repository's branch protection settings, so a failing platform or version blocks a merge. This is a GitHub setting, not a code change.

## B. High priority: finish the documentation

The reference pages should be approachable without prior knowledge of the design. The aim is that a new user can succeed from the README alone.

### B1. Reference clean-up

- Every public function and class has a docstring that says what it returns on success, what it returns on failure, and what it raises. Audit Carmen, Livy, Runtime and Stylus for gaps first, then Scriptor.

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
- Documentation passes the Doxygen run with no warnings, and a first-time reader can complete the README quickstart.
- Every public function and class documents its return values, failure values and exceptions.

Out of scope for this plan: the C++ implementation, streaming reads of very large files, directory watching, encoding detection, history persistence, and any sandboxing or authorization in `root`.
