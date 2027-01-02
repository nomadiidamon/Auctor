@page concepts Auctor Concepts

Auctor: A standalone utility library for diagnostics, filesystem operations, data processing, and terminal interaction. It provides reusable operations without taking ownership of an application's domain model, configuration meaning, or policy. It was developed by extracting common logic from [Domus-AI](https://github.com/nomadiidamon/Domus-AI), but does not require Domus-AI.

## One contract, idiomatic implementations

Python and C++ are independent implementations of one language-neutral semantic contract. The contract is about observable behavior, not identical source code or a shared runtime.

Equivalent public concepts should remain recognizable across languages while following local conventions. For example:

| Concept | Python style | C++ style |
|---|---|---|
| Read text | `read_text()` | `ReadText()` |
| Create category | `create_category()` | `CreateCategory()` |
| Retrieve last failure | `get_last_failure()` | `GetLastFailure()` |

Return types use each language's normal vocabulary while preserving the same semantic outcome. A failed optional read can be `None` in Python and an empty `std::optional` in C++; a failed mutation is `False` / `false`. The shared contract is documented in [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html).

## Language-independent boundaries

- **Carmen is filesystem I/O.** Its `root` argument, where offered, is path context (`root / path`), not an authorization or permission system.
- **Scriptor is interpretation.** It parses, serializes, and recognizes structured content in memory; it does not own file access.
- **Stylus is terminal interaction.** It handles terminal-oriented presentation and input without imposing application workflow.
- **Livy is diagnostics.** A Livy instance owns its logging and last-failure context; it is not a factory for a global logger.
- **Runtime is lifecycle and package-settings coordination.** It aggregates namespaced package defaults into an Auctor-owned mapping and coordinates infrastructure lifecycle; it does not modify process-global `os.environ`.

The intended flow is to compose these responsibilities: read data with Carmen, interpret it with Scriptor, present or request input with Stylus, and record diagnostics with Livy. Applications remain responsible for their own policies and decisions.

The component names draw on Latin writing terms and classical authors. Their
individual references explain how each name relates to its responsibility:
[Carmen](https://nomadiidamon.github.io/Auctor/carmen.html),
[Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html),
[Stylus](https://nomadiidamon.github.io/Auctor/stylus.html), and
[Livy](https://nomadiidamon.github.io/Auctor/livy.html).

## Generic, not domain-specific

Auctor APIs should describe reusable operations rather than encode meanings from a consuming application. Configuration access can read or set a key without knowing what it means. Runtime owns namespaced package defaults and their in-memory values; Scriptor.Config will inspect and update configuration content in memory. Carmen or the caller handles reading and writing external sources. Category names are selected by consumers. A filesystem root provides context but does not grant or restrict authority.

This separation keeps the package useful outside its source project and allows each component to be adopted independently.

## Further reading

- [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) describes the component tree, module boundaries, repository layout, and implementation status.
- [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html) describes the shared failure contract.
- [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html) documents package-default aggregation and Runtime-owned settings.
- [Livy](https://nomadiidamon.github.io/Auctor/livy.html) and [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html) describe their current Python APIs.