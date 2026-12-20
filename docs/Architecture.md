@page architecture Auctor Architecture

Auctor: A standalone utility library for diagnostics, filesystem operations, data processing, and terminal interaction. Its components have distinct responsibilities so applications can use them independently and implementations can evolve without importing application-specific policy.

## Component map

```text
Auctor
|-- EnvironmentDefaults
|-- Runtime
|-- Livy
|-- Carmen
|   |-- Cicero
|   |-- Ovid
|   `-- Herodotus
|-- Scriptor
|   |-- JSON
|   |-- Config
|   |-- Parsing
|   |-- Fences
|   `-- Lines
`-- Stylus
    |-- Colors
    |-- TTY
    |-- Prompt
    `-- Spinner
```

| Component | Responsibility | Submodules |
|---|---|---|
| EnvironmentDefaults | Declare immutable, namespaced package settings | Root contract for package default providers |
| Runtime | Aggregate package defaults and coordinate lifecycle | Environment mapping; other managed services as implemented |
| Livy | Logging, categories, diagnostics, and last-failure tracking | `Livy`, `Category`, `Failure` |
| Carmen | Move information between the filesystem and memory | Cicero (read), Ovid (write), Herodotus (discovery, mutation, and operation history) |
| Scriptor | Interpret and transform information in memory | JSON, Config, Parsing, Fences, Lines |
| Stylus | Provide terminal-facing utilities | Colors, TTY, Prompt, Spinner |

Package settings stay Auctor-owned. Runtime aggregates package defaults into a namespaced in-memory mapping. Scriptor.Config will interpret and edit configuration content in memory; Carmen or the caller owns file access and persistence.

The architectural boundary is: **Carmen moves information between the filesystem and memory; Scriptor interprets it in memory; Stylus mediates with the terminal; Livy records what happened.** Runtime coordinates lifecycle rather than owning those domain responsibilities.

## Relationships

- Cicero may delegate format interpretation to Scriptor, such as parsing JSON after reading file contents.
- Ovid may delegate serialization or formatting to Scriptor before writing the result.
- Carmen operations return simple public outcomes, report diagnostic detail through an injected Livy, and record attempted operations in Herodotus history. Herodotus, Cicero, and Ovid do this.
- Stylus is a terminal utility group and does not depend on Livy.
- Consumers choose their own category names and domain meanings; Auctor does not impose application configuration, authorization, or policy.

These are component boundaries, not a requirement that every operation initialize or call every other component. Each subsystem should remain usable on its own where practical.

## Repository layout

```text
README.md          Project overview and entry points
docs/              Architecture, concepts, semantics, and component references
examples/python/   Python examples
examples/cpp/      C++ examples
python/             Python package, tests, and development scripts
cpp/                Reserved for the planned C++ implementation
```

The Python package source is under `python/src/Auctor/`:

```text
Auctor/
|-- environment.py
|-- Runtime/
|-- Livy/
|-- Carmen/
|   |-- Cicero/
|   |-- Ovid/
|   `-- Herodotus/
|-- Scriptor/
`-- Stylus/
    |-- Colors/
    |-- TTY/
    |-- Prompt/
    `-- Spinner/
```

## Implementation status

The repository is designed for independent Python and C++ implementations of a shared semantic contract. Status is not the same as architectural intent:

| Area | Python | C++ |
|---|---|---|
| Livy | Implemented | Planned |
| Runtime environment defaults | Implemented | Implemented as `Auctor` lifecycle by the top-level Python object |
| Stylus Colors, Prompt, Spinner, TTY | Implemented | Planned |
| Carmen.Herodotus | Python discovery (`exists`, `list_dir`, `find`, `stat`), mutation (`make_dir`, `remove_*`, `copy`, `move`), and bounded operation history with outcomes; Livy reporting and Runtime defaults | Planned |
| Carmen.Cicero | Python all-or-nothing reads (`read_text`, `read_bytes`, `read_chunk`, `open_lines`) with a `max_bytes` limit; history, Livy reporting and Runtime defaults | Planned |
| Carmen.Ovid | Python atomic writes (`write_text`, `write_bytes`, `write_lines`), appends, `truncate`, and read-modify-write edits (`replace_text`, `insert_text`); history, Livy reporting and Runtime defaults | Planned |
| Scriptor.JSON | Initial Python implementation: in-memory JSON parsing and serialization | Planned |
| Scriptor shared contract | Python format, detection-result, and operation-error types | Initial implementation |
| Scriptor.Config.JSON | Python top-level JSON configuration reads and targeted content-string edits | Initial implementation |
| Scriptor.Config.INI/ENV | Python sectioned INI and assignment-based ENV content reads and targeted edits | Initial implementation |
| Scriptor.Parsing format detection | Python explicit-hint, filename, and conservative content detection for JSON, INI, and ENV | Initial implementation |
| Scriptor.Config facade | Python in-memory get/set/add/remove dispatch with detection errors | Initial implementation |
| Scriptor.Fences, XML, YAML, Python, CPP, Lua | Python fenced-block discovery, format detection, and in-memory conversion; code is recognized, never translated | Initial implementation |
| Scriptor.Lines | Python `LineReader` for in-memory line-by-line reading with exact line endings | Planned |
| Scriptor.Parsing patterns | Recognition patterns for additional languages or schemas | Outside the current Python scope |

The `cpp/` directory is currently empty. The implemented Python Runtime settings, Livy, Carmen.Herodotus, Carmen.Cicero, Carmen.Ovid, Scriptor.JSON, and Stylus APIs are documented in [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html), [Livy](https://nomadiidamon.github.io/Auctor/livy.html), [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html), [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html) and [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html), [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html), and [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html). Those references describe current behavior; this architecture describes the broader component model.

## Further reading

- [Concepts](https://nomadiidamon.github.io/Auctor/concepts.html) explains the cross-language API approach and language-independent design ideas.
- [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html) defines expected failures and the shared behavioral contract.
- [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html) documents package environment defaults and current Runtime settings.
- [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html) documents in-memory interpretation utilities.
- [Livy](https://nomadiidamon.github.io/Auctor/livy.html) documents the implemented Python logging and diagnostics API.
- [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html) documents the filesystem component, its shared conventions, and its status.
- [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) documents the implemented Python discovery, mutation, and operation history API.
- [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html) documents the implemented Python terminal utilities.