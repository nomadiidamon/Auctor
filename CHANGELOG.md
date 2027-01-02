# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Top-level `Auctor` runtime object with lazy Cicero, Ovid and Herodotus components, shared Livy/history infrastructure, repeatable lifecycle methods, context-manager support, environment isolation, `last_failure`, `log_file`, and `scriptor`/`stylus` modules.
- Top-level exports for Livy and Carmen diagnostic types: `Category`, `Failure`, `shutdown_all`, `OperationHistory`, `OperationRecord`, `OperationOutcome`, and `EditReport`.
- Auctor quickstart and shared-history examples.
- An Auctor Guides page with six task-based sections and runnable examples for file operations, config edits, diagnostics, shared history, locking, and application lifecycle.
- A glossary and a centralized failure-values reference.
- Platform-specific and virtual-environment installation instructions for both READMEs.
- Documentation generation and removal scripts that keep generated output under `docs/generated/` and preserve templates, unmanaged files, and modified generated files.
- Doxygen regression tests for Python API groups, embedded documentation, redirects, guides, and documentation tools.
- Public Python API docstring regression coverage verifies that classes and functions document their public purpose and, when annotated, return and exception behavior.
- Tests that execute the Python quickstart and failure examples shown in both READMEs.
- A `py.typed` marker, a `mypy` configuration, and `mypy` in the `dev` extra.
- Ruff linting and formatting, configured in `ruff.toml` and included in the `dev` extra. `tools/lint.py` lists the files that need adjustment or fixes them with `--fix`; CI and a new pre-commit hook run the check.
- `tools/tasks.py`, the shared commands for the build, documentation and test workflows and the pre-commit hooks.
- CI tests that run the README virtual-environment install commands against the checkout, and tests for every README Python block.
- A `tests.yml` workflow that runs the suite and examples on the latest Ubuntu, Windows and macOS images with Python 3.10 to 3.14, once without PyYAML, plus a `mypy` job, on every push and pull request. It annotates failures, writes a job summary through `tools/ci_report.py`, and has a C++ job that starts running once `cpp/premake5.lua` exists.

### Changed
- Documentation generation removes Doxygen's repeated section anchors, clearing the duplicate-reference warnings from the PDF build.
- All Python files are formatted with Ruff using space indentation and a 120 character line limit.
- Pre-commit hooks pick one Python 3.10+ interpreter, preferring an activated virtual environment, and run the tests when documentation, workflow, hook or tool files are staged too. Reinstall the hooks to pick up the changes.
- The encoding check also covers `.dox`, `.pyw` and `.markdown` files and the root documentation files, and is the same locally and in CI.
- The READMEs state that the PyPI 0.4.5 release predates the `Auctor` object and explain how to install from a clone.
- Clarified the classical and Latin-inspired component names and how they relate to each component's responsibilities.
- Expanded Python API docstrings and linked illustrative snippets to runnable examples, including clarification that diagnostic errors can contain source excerpts.
- Completed the public-reference docstring audit: return values, success/failure sentinels and raised exceptions are documented across the facade, Runtime, Carmen, Scriptor, Livy, and Stylus APIs. Corrected descriptions of `Auctor.start()` with an injected Livy and of malformed INI handling in `Ovid` config edits.
- Release builds run the tests and documentation workflows for the same ref; PyPI publishing requires both checks and a successful package build. Manual builds do not publish.
- Documentation verification runs separately from GitHub Pages deployment, allowing release builds to verify the documentation without deploying it.
- Python build metadata now comes from `project.ini`, which is included in source distributions.
- The pre-commit hook and release workflow check package and Doxygen versions against `project.ini` and report mismatches.
- Carmen, `OperationHistory`, and TTY constructors accept optional environment snapshots, allowing per-object settings to remain independent of module-level Runtime state.
- Carmen file locking now uses advisory sidecar locks for Ovid edits/appends and optionally Herodotus moves.
- Cicero and Ovid gain JSON, JSON Lines, YAML, XML and config helpers backed by Scriptor.
- File copies with overwrite use a destination-directory temporary file and atomic replacement; non-empty directory removal and lock/invalid-content failures have dedicated outcomes.
- Expanded regression tests for Runtime isolation, lock handling, Scriptor helper failures, config preservation, and atomic copy failures.
- Updated Carmen examples to demonstrate direct Scriptor composition and helper methods.
- The root and Python READMEs now have a plain-English quickstart, component-selection guide, and worked failure explanation.
- Python implementation files and public API members have Doxygen markers and nested Python API groups, including component, contract, Scriptor, Stylus, and Livy subgroups.
- Package documentation and READMEs are embedded in their API groups, with redirects for former page URLs; guide examples are registered with Doxygen and linked from the consolidated guides page.
- Generated Doxygen output is ignored by Git while the HTML source templates remain tracked.
- The documentation deployment workflow watches documentation inputs, validates UTF-8 including Python files, displays Doxygen diagnostics, and runs documentation tests before publishing.

### Fixed
- `Herodotus.find` rejects absolute patterns with `ValueError`; its documentation clarifies that `..` patterns can return matches outside `root`.
- `Ovid.insert_text` rejects offsets inside CRLF pairs, preserving the line ending.
- `Cicero` rejects FIFO, device, and other non-regular files as `WRONG_TYPE` instead of attempting to read them.
- `Ovid` rejects destination paths ending in `/` or `\` with `ValueError`.
- Livy process-exit shutdown now documents and verifies that registered active loggers are flushed and closed.
- Carmen maps filesystem name-too-long errors to the clear `NAME_TOO_LONG` operation outcome.
- Carmen maps symbolic-link loops to the new `SYMLINK_LOOP` operation outcome instead of `OTHER_ERROR`.
- `Config` ENV and INI edits handle content that uses lone `\r` line endings. Before, INI options were not found and `ENV.remove_entry` removed the whole content.
- `Config` ENV and INI edits keep a final `\r` line ending in mixed-ending content.
- INI `set_value` and `add_entry` raise `ValueError` for values that would not read back unchanged (surrounding whitespace, or a `#` or `;` comment marker).
- Sidecar locking propagates unexpected OS errors instead of reporting them as lock contention; Carmen records and logs the actual failure.
- Carmen references now describe advisory locking, format helpers, JSON `null`, and atomic copy and cross-device move behavior.
- `Auctor` no longer changes the logging setting of a `livy` passed in by the caller, so several objects can share one Livy.
- `Scriptor.Config.ENV.get_value` treats `#` and `;` inside a quoted value as text. `set_value` and `add_entry` quote values that would otherwise read back changed (leading whitespace, ` #` or ` ;`, or surrounding quotes) and raise `ValueError` when no quote style fits.
- `Livy` records and reads its last-failure state under its lock.
- The Windows virtual-terminal helper returns `False` when `ctypes` or `msvcrt` cannot be imported, instead of raising `NameError`.
- `Spinner.stop()` leaves the line untouched and keeps the worker registered when the worker does not stop within the join timeout.
- A Livy process-exit test supplies `PYTHONPATH` to its subprocess so it passes without an editable install.
- `FileLock` and `Spinner` context-manager `__exit__` methods are annotated as returning `None`, and `Livy` path parameters accept any `os.PathLike[str]`.
- The config-editing guide example no longer passes `newline` to `Path.read_text`, which only exists on Python 3.13 and newer.
- Tests and examples that need PyYAML are skipped when it is not installed instead of failing.
- The Windows terminal helper returns `False` immediately on other platforms, so it type-checks on Linux and macOS.
- Module-level constants and type aliases now appear in the generated API documentation with Doxygen 1.9.8, the version Ubuntu installs; their redundant `@var` markers were removed.

## [0.4.5] - 2026-12-10

### Added
- Scriptor: JSON parsing, serialization and key/value edits; JSON Lines; JSON pointer and patch helpers; YAML; XML; `Config` get/set/add/remove for JSON, INI and ENV; format detection; fenced-block conversion; `LineReader`.
- Carmen: `Herodotus` (discovery, mutation, history), `Cicero` (reads) and `Ovid` (atomic writes and edits), with examples, tests and docs.
- Per-module example and test runner scripts (`.py`, `.sh`, `.bat`).

### Changed
- Shared example runner moved to `python/tools/`.

### Fixed
- Test failures on Windows.

## [0.2.1]

### Fixed
- Build workflow: manual dispatch and new-tag triggers for PyPI publishing.

## [0.2.0]

### Added
- Stylus: colors, prompt, spinner and TTY detection.
- Runtime and environment/package defaults.
- Pre-commit hooks and PyPI release workflow.

### Changed
- PyPI package name is now `auctor-utils`.

[Unreleased]: https://github.com/nomadiidamon/Auctor/compare/v0.4.5...HEAD
[0.4.5]: https://github.com/nomadiidamon/Auctor/compare/v0.2.1...v0.4.5
[0.2.1]: https://github.com/nomadiidamon/Auctor/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/nomadiidamon/Auctor/releases/tag/v0.2.0
