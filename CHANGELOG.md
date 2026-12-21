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

### Changed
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
- Sidecar locking propagates unexpected OS errors instead of reporting them as lock contention; Carmen records and logs the actual failure.
- Carmen references now describe advisory locking, format helpers, JSON `null`, and atomic copy and cross-device move behavior.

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
