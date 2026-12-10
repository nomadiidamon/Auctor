# Auctor Migration and Architecture Plan

**Status:** Design agreed; implementation planning  
**Target package:** `Auctor`  
**Source project:** Domus-AI  
**Purpose:** Extract and redesign shared filesystem, parsing, terminal, logging, and utility capabilities into a pure, standalone, dual-language package.

> **Important:** Auctor is not an MCP package, permission system, model/runtime package, or Domus-AI-specific configuration layer. It is a standalone mechanism library with a shared semantic API implemented independently in Python and C++.

---

## 1. Executive summary

Auctor replaces the earlier Scribe concept with a broader, deliberately structured package.

The architecture is:

```text
Auctor
├── Runtime
├── Livy
├── Carmen
│   ├── Cicero
│   ├── Ovid
│   └── Herodotus
├── Scriptor
└── Stylus
```

Their responsibilities are:

- **Runtime** — initializes and shuts down Auctor-wide infrastructure.
- **Livy** — logging, diagnostics, categories, and historical accounting.
- **Carmen** — filesystem interaction.
  - **Cicero** — reading.
  - **Ovid** — writing/editing.
  - **Herodotus** — filesystem discovery, management operations, and the history of Carmen operations.
- **Scriptor** — structured data, configuration, parsing, fences, and format interpretation.
- **Stylus** — terminal/UI utilities, colors, TTY handling, prompting, and the spinner.

The central architectural rule is:

> **Carmen moves information between the filesystem and memory; Scriptor transforms and interprets information in memory; Stylus mediates with the terminal; Livy records what happened.**

Auctor must be usable independently of Domus-AI.

---

# 2. Shared cross-language contract

Auctor has one language-neutral semantic contract.

Python and C++ are separate implementations of that contract rather than one being derived from the other.

### Naming

The architecture documentation names operations in PascalCase:

```text
ReadText
WriteText
GetLastFailure
CreateCategory
```

Python implementations may use normal Python casing:

```python
read_text()
write_text()
get_last_failure()
create_category()
```

C++ implementations use the shared PascalCase names:

```cpp
ReadText()
WriteText()
GetLastFailure()
CreateCategory()
```

The names differ syntactically, but their semantics must be equivalent.

### Paths

Carmen APIs accept a path and an optional `root`.

`root` is a filesystem context, not an authorization system.

Conceptually:

```text
resolved path = root / path
```

when a root is supplied.

Both implementations should accept their language's normal path/string representations.

---

# 3. Repository layout

The repository is dual-language from the beginning, even though the initial C++ implementation is planned rather than implemented.

```text
Auctor/
├── README.md
├── LICENSE
├── docs/
│   ├── Architecture.md
│   ├── Semantics.md
│   ├── Carmen.md
│   ├── Scriptor.md
│   ├── Runtime.md
│   ├── Stylus.md
│   └── Livy.md
│
├── examples/
│   ├── python/
│   └── cpp/
│
├── python/
│   ├── pyproject.toml
│   ├── Auctor/
│   │   ├── __init__.py
│   │   ├── environment.py
│   │   ├── Runtime/
│   │   ├── Carmen/
│   │   │   ├── __init__.py
│   │   │   ├── Cicero/
│   │   │   │   └── __init__.py
│   │   │   ├── Ovid/
│   │   │   │   └── __init__.py
│   │   │   └── Herodotus/
│   │   │       └── __init__.py
│   │   ├── Scriptor/
│   │   │   ├── __init__.py
│   │   │   ├── JSON/
│   │   │   ├── Config/
│   │   │   ├── Parsing/
│   │   │   └── Fences/
│   │   ├── Stylus/
│   │   │   ├── __init__.py
│   │   │   ├── Colors/
│   │   │   ├── TTY/
│   │   │   ├── Prompt/
│   │   │   └── Spinner/
│   │   └── Livy/
│   │       └── __init__.py
│   └── tests/
│
└── cpp/
    ├── premake5.lua
    ├── include/
    │   └── Auctor/
    │       ├── Runtime/
    │       ├── Carmen/
    │       │   ├── Cicero/
    │       │   ├── Ovid/
    │       │   └── Herodotus/
    │       ├── Scriptor/
    │       ├── Stylus/
    │       └── Livy/
    ├── src/
    └── tests/
```

### Packaging requirements

- Python source directory is exactly `python`.
- Python has a `pyproject.toml`.
- C++ source directory is exactly `cpp`.
- C++ uses Premake 5.
- Root `examples/` contains separate `python/` and `cpp/` examples.
- Cicero, Ovid, and Herodotus each have their own directory and `__init__.py`.
- Livy, Scriptor, and Stylus each have their own package initialization.
- Each Carmen subsystem can be used independently.

---

# 4. Runtime

Auctor provides a runtime lifecycle for infrastructure that needs initialization.

## Initialization

Conceptually:

```python
Auctor.initialize_auctor()
```

initializes:

- Livy
- Herodotus
- any future runtime-managed systems

The runtime accepts optional paths for the Livy and Herodotus persistent files.

If no path is supplied, each uses the process current working directory.

## Shutdown

```python
Auctor.shutdown_auctor()
```

performs orderly cleanup.

Initialization and shutdown should be safe to call repeatedly.

## Implicit initialization

If a consumer uses an Auctor subsystem without explicitly initializing the runtime:

1. Auctor self-initializes.
2. A one-time warning is emitted recommending explicit initialization.
3. Normal operation continues.

There should be no semantic difference between explicit and implicit initialization after initialization has completed.

Explicit initialization is preferred because it gives consumers deterministic lifecycle control.

## Package environment defaults

Packages contribute immutable, namespaced defaults through child declarations of the root `EnvironmentDefaults` contract. Runtime uses an explicit provider catalog to aggregate declarations during initialization; providers do not register themselves as import side effects. Duplicate fully qualified keys are an error.

Runtime owns an in-memory mapping separate from process-global `os.environ`. Package defaults are the initial values. Package users may override values in memory; when the package-wide environment file is added, file values will be applied between defaults and in-memory overrides:

```text
package defaults < file overrides < in-memory overrides
```

Keys are package-qualified dotted paths, such as `Stylus.TTY.FORCE_COLOR`. Runtime exposes namespace-scoped snapshots for consumers. Updating Runtime settings affects snapshots requested afterward; existing snapshots remain unchanged.

The environment file is future work. Runtime will use Scriptor.Config for file access once that subsystem is implemented. Runtime and TTY do not read or write process-global environment variables as shared storage.

The Python implementation currently provides `EnvironmentDefaults`, Runtime's in-memory aggregation and override API, and the Stylus TTY defaults provider. Full lifecycle coordination for other services and environment-file persistence remain planned.
The Python implementation currently provides `EnvironmentDefaults`, Runtime's in-memory aggregation and override API, and the Stylus TTY defaults provider. The explicit Python wrappers are `initialize_auctor()`, `shutdown_auctor()`, and `is_auctor_initialized()`. Full lifecycle coordination for other services and environment-file persistence remain planned.

Environment-default examples live under `examples/python/auctor/`; Runtime lifecycle and settings examples live under `examples/python/runtime/`. Root contract tests live under `python/tests/Auctor/`, separate from `python/tests/Runtime/`.

---

# 5. Livy

Livy is an actual object representing a logging/accounting context.

It is not merely a logger factory.

## Responsibilities

Livy provides:

- initialization
- shutdown
- logging/accounting
- categories
- detailed internal diagnostics
- last-failure information
- lifecycle tracking of Livy instances

## Instance API

Conceptual shared operations:

```text
Initialize
Shutdown
IsInitialized
Info
Debug
Warning
Error
Exception
CreateCategory
GetLastFailure
```

Python may expose:

```python
livy.info(...)
livy.debug(...)
livy.warning(...)
livy.error(...)
livy.exception(...)
livy.create_category(...)
livy.get_last_failure()
```

C++ uses the corresponding PascalCase API.

## Instance-specific failures

`GetLastFailure()` is instance-based.

```text
Livy A → GetLastFailure() → A's last failure
Livy B → GetLastFailure() → B's last failure
```

Instances must not accidentally share last-failure state.

## Instance lifecycle

Auctor must internally keep track of active Livy instances and ensure they are shut down properly.

This is intentional future-proofing for the possibility that Livy instances may eventually own worker threads and perform logging asynchronously.

The lifecycle mechanism should therefore support orderly teardown even if Livy later becomes threaded.

## Categories

Livy supports externally named categories.

Conceptually:

```python
category = livy.create_category("Migration")
category.info(...)
```

Category names are simple strings.

Auctor does not prescribe application-specific category names or meanings.

Examples might include:

```text
Migration
Filesystem
Parser
Network
UI
```

but these are consumer choices.

## Logging paths

Livy initialization accepts an optional path for its log output.

If omitted, the current working directory is used.

The exact log filename and persistent format remain implementation details to be defined.

---

# 6. Carmen

Carmen is the filesystem subsystem.

It is deliberately divided into three independent systems:

```text
Carmen
├── Cicero
├── Ovid
└── Herodotus
```

They should be independently importable and usable.

Carmen has no direct relationship to:

- MCP
- authorization
- permissions
- Custos
- Domus-AI runtime policy

The optional `root` parameter is simply filesystem context.

---

# 7. Cicero — reading

Cicero retrieves information from the filesystem.

Conceptual API:

```text
Read
ReadText
ReadBytes
ReadJSON
ReadFenced
```

### Shared semantics

| Operation | Success | Expected failure |
|---|---|---|
| `Read` | Value | Empty/non-value |
| `ReadText` | Text | `None` / empty |
| `ReadBytes` | Bytes | `None` / empty |
| `ReadJSON` | Structured value | `None` / empty |
| `ReadFenced` | Parsed/recognized fenced content | `None` / empty |

Every operation records a Carmen operation in Herodotus.

Cicero uses Scriptor when interpretation is requested.

For example:

```text
Cicero.ReadJSON
    ↓
read filesystem contents
    ↓
Scriptor.JSON.Parse
    ↓
structured value
```

Cicero itself does not become the JSON parser.

---

# 8. Ovid — writing

Ovid persists information to the filesystem.

Conceptual API:

```text
Write
WriteText
WriteBytes
WriteJSON
WriteFenced
```

### Shared semantics

| Operation | Success | Expected failure |
|---|---|---|
| `Write` | `true` | `false` |
| `WriteText` | `true` | `false` |
| `WriteBytes` | `true` | `false` |
| `WriteJSON` | `true` | `false` |
| `WriteFenced` | `true` | `false` |

Ovid uses Scriptor for serialization and formatting.

For example:

```text
value
  ↓
Scriptor.JSON.Serialize
  ↓
text
  ↓
Ovid.WriteText
```

Every operation records a Carmen operation in Herodotus.

---

# 9. Herodotus — filesystem operations

Herodotus owns filesystem operations other than direct content reading/writing.

## Discovery

The intended discovery surface includes:

```text
Find
Search
Walk
Tree
Exists
Stat
```

The exact semantic distinction between `Find` and `Search` remains an implementation/design task.

Expected discovery failures generally return empty/non-values rather than throwing.

## Mutation

Herodotus includes:

```text
Delete
Move
Copy
Rename
Mkdir
```

Successful mutations return `true`.

Expected operational failures return `false`.

Programming/invariant failures use exceptions.

Every operation is recorded in Herodotus history.

---

# 10. Herodotus history

Herodotus maintains an **in-memory history of all Carmen operations**.

This includes:

- Cicero operations
- Ovid operations
- Herodotus operations
- successful operations
- failed operations

The history is not merely filesystem metadata. It is a record of what Carmen actually attempted and what happened.

## Conceptual record

A record must contain enough information to answer:

- What operation occurred?
- Which Carmen component performed it?
- What target was involved?
- When did it occur?
- Did it succeed?
- What failure information is available, if it failed?

A conceptual record may resemble:

```python
{
    "component": "Cicero",
    "operation": "ReadText",
    "target": "config.json",
    "success": True,
    "timestamp": "...",
}
```

A failure may resemble:

```python
{
    "component": "Ovid",
    "operation": "WriteText",
    "target": "output.txt",
    "success": False,
    "failure": "...",
    "timestamp": "...",
}
```

The exact record schema remains to be finalized.

## Consumer representations

History must be accessible in memory and be:

- dictionary-able
- text-writeable

The exact APIs and text format remain open.

Conceptually:

```text
History
  ↓
dictionary/list representation
```

and:

```text
History
  ↓
text representation
  ↓
optional persistent history file
```

## Persistent history

Herodotus initialization accepts an optional history path.

If omitted, the current working directory is used.

History remains in memory regardless of whether a persistent path is configured.

Persistence should not require every Carmen operation to synchronously rewrite the history file.

---

# 11. Carmen, Livy, and Herodotus failure relationship

These systems intentionally have different responsibilities.

```text
Carmen operation
       │
       ├── success
       │      └── normal return
       │
       └── expected failure
              ├── public failure value
              ├── internal Livy diagnostic
              └── Herodotus history record
```

For example:

```text
Cicero.ReadText()
    │
    ├── returns None
    ├── Livy records detailed failure information
    └── Herodotus records the failed Carmen operation
```

Livy explains the failure.

Herodotus remembers the operation.

Carmen provides the simple public return value.

---

# 12. Failure semantics

Auctor does **not** expose a general public Result/Error framework.

Expected operational failures use simple return semantics.

### Reads and discovery

Return an empty/non-value:

```text
Python: None / empty collection / equivalent
C++: std::optional empty / empty collection / equivalent
```

### Mutations

Return:

```text
Python: False
C++: false
```

on expected operational failure.

### Programming failures

Programming bugs, violated invariants, and impossible internal states raise/throw exceptions.

The shared rule is:

> **Environmental/operational failure is a normal failure value; programming failure is an exception.**

Python and C++ must preserve this distinction.

---

# 13. Internal Livy diagnostics

Auctor may have internal-only failure and verification machinery.

This machinery is not part of the public Auctor API.

Internal components can use detailed error information for verification and diagnostics, particularly Carmen tool operations.

External consumers receive simple values:

```text
read failure → None/empty
mutation failure → false
```

The internal Livy instance retains the diagnostic details and exposes them through its instance-level `GetLastFailure()` operation.

Auctor must not require consumers to adopt a Result/Error framework.

---

# 14. Scriptor

Scriptor handles interpretation and transformation of information in memory.

```text
Scriptor
├── JSON
├── Config
├── Parsing
└── Fences
```

The conceptual boundary is:

```text
Carmen:
filesystem ↔ memory

Scriptor:
memory ↔ structured meaning
```

---

# 15. Scriptor JSON

Conceptual API:

```text
Parse
Serialize
```

### `Parse`

Input:

```text
text or bytes
```

Success:

```text
structured value
```

Expected parse failure:

```text
empty/non-value
```

### `Serialize`

Input:

```text
structured value
```

Success:

```text
serialized representation
```

Expected serialization failure:

```text
empty/non-value
```

The C++ implementation should use `nlohmann/json`.

The shared API must not expose `nlohmann::json` as a cross-language requirement.

---

# 16. Scriptor Config

Config is intentionally generic.

Conceptual API:

```text
Get(path, key)
Set(path, key, value)
```

Example:

```text
Config.Get("config.json", "model.name")
Config.Set("config.json", "model.name", "foo")
```

Auctor does not know what `model.name` means.

It does not know Domus-AI configuration semantics.

It only provides generic access to structured configuration data.

Expected `Get` failures return an empty/non-value.

Expected `Set` failures return `false`.

Runtime will use these generic operations to persist the future Auctor-wide package environment file. Scriptor.Config remains unaware of the meaning or precedence of individual keys.

---

# 17. Scriptor Parsing

Parsing is the underlying pattern-recognition machinery.

Conceptual API:

```text
Find
Match
Extract
```

Its responsibility is recognizing patterns rather than imposing domain-specific interpretation.

Fences builds on this machinery.

---

# 18. Scriptor extension parsing

Scriptor includes a parser/registry for file extensions.

Its purpose is to allow file-reading systems such as Cicero to understand files with additional context.

The semantic requirement is:

> Given a filesystem path, filename, or extension, Scriptor can identify useful format information that another component may use to interpret the file.

The exact extension-parser API and descriptor shape are intentionally **not yet frozen**.

This remains an implementation/design task.

---

# 19. Scriptor Fences

Fences builds on Parsing.

Conceptual API:

```text
Find
Extract
Parse
Convert
```

The division is:

```text
Fences
   │
   ├── Parsing → recognize the fence
   │
   └── format handler → interpret/convert its contents
```

For example:

```text
```json
{"name": "Auctor"}
```
```

Fences recognizes the fenced block and its language label, then delegates JSON interpretation to Scriptor.JSON.

---

# 20. Stylus

Stylus owns terminal-facing utilities.

```text
Stylus
├── Colors
├── TTY
├── Prompt
└── Spinner
```

## Colors

Janus's existing `PrintColors` moves here.

The ANSI values should be preserved during the initial migration.

Stylus may later provide higher-level styling helpers.

## TTY

TTY provides terminal-state utilities. The Python API is a `TTY` class with `is_tty()`, `supports_color()`, and `get_size()` methods.

- `TTY(stream=None)` uses the supplied output stream, or resolves `sys.stdout` when a method is called.
- At construction, the instance obtains a snapshot of the `Stylus.TTY` settings from Runtime. It does not read Scriptor.Config or process-global `os.environ` directly.
- `is_tty()` returns a boolean and treats missing or failing `isatty()` checks as false.
- `supports_color()` honors `FORCE_COLOR` first; otherwise `NO_COLOR` or `TERM=dumb` disables color; otherwise the stream must be a TTY. On Windows, virtual-terminal processing is enabled for console handles when needed; failure means color is unsupported.
- `get_size()` returns `os.terminal_size`, or `None` when the stream is not a TTY or its dimensions cannot be obtained.
- Runtime updates affect TTY instances created afterward; existing instances retain their settings snapshot.
- TTY reports capabilities only. Automatic ANSI suppression in Colors, Prompt, or Spinner is deferred.

The shared cross-language semantics are terminal detection, color support, and optional dimensions. Python follows snake_case naming; the exact C++ spelling remains an implementation decision.

## Prompt

Prompt provides interactive terminal prompting.

Candidate operations include:

```text
Ask
Confirm
Select
```

The final surface remains an implementation/design task.

## Spinner

The spinner currently embedded in Janus moves into Stylus.

Candidate operations include:

```text
Start
Update
Stop
IsRunning
```

Spinner cleanup should be deterministic and should not leave terminal state corrupted.

---

# 21. Shared API matrix

The following is the current canonical matrix.

| Component | Operation | Inputs | Success | Expected failure | Side effects |
|---|---|---|---|---|---|
| Runtime | `Initialize` | optional paths/options | Runtime active | internal diagnostic / initialization failure handling | Initializes managed systems |
| Runtime | `Shutdown` | none | Clean shutdown | internal cleanup diagnostics | Shuts down managed systems |
| Runtime | `IsInitialized` | none | boolean | — | none |
| Cicero | `Read` | path, root | value | empty/non-value | Herodotus record |
| Cicero | `ReadText` | path, root, optional context | text | `None`/empty | Herodotus record |
| Cicero | `ReadBytes` | path, root | bytes | `None`/empty | Herodotus record |
| Cicero | `ReadJSON` | path, root | structured value | `None`/empty | Herodotus record |
| Cicero | `ReadFenced` | path, root | fenced interpretation | `None`/empty | Herodotus record |
| Ovid | `Write` | path, value, root | `true` | `false` | Herodotus record |
| Ovid | `WriteText` | path, text, root | `true` | `false` | Herodotus record |
| Ovid | `WriteBytes` | path, bytes, root | `true` | `false` | Herodotus record |
| Ovid | `WriteJSON` | path, value, root | `true` | `false` | Herodotus record |
| Ovid | `WriteFenced` | path, fenced data, root | `true` | `false` | Herodotus record |
| Herodotus | `Find` | target/options/root | matches | empty | History record |
| Herodotus | `Search` | target/options/root | matches | empty | History record |
| Herodotus | `Walk` | path/options/root | collection/iterator | empty | History record |
| Herodotus | `Tree` | path/root | tree | empty | History record |
| Herodotus | `Exists` | path/root | boolean | `false` where appropriate | History record |
| Herodotus | `Stat` | path/root | metadata | empty/non-value | History record |
| Herodotus | `Delete` | path/root/options | `true` | `false` | History record |
| Herodotus | `Move` | source/destination/root | `true` | `false` | History record |
| Herodotus | `Copy` | source/destination/root | `true` | `false` | History record |
| Herodotus | `Rename` | path/name/root | `true` | `false` | History record |
| Herodotus | `Mkdir` | path/root/options | `true` | `false` | History record |
| Herodotus | `GetHistory` | optional query/filter | history | empty history | none |
| Herodotus | `ClearHistory` | none/options | `true` | `false` | Clears memory |
| Herodotus | `WriteHistory` | optional path | `true` | `false` | Persistent history |
| Scriptor.JSON | `Parse` | text/bytes | structured value | empty/non-value | none |
| Scriptor.JSON | `Serialize` | structured value | text/bytes | empty/non-value | none |
| Scriptor.Config | `Get` | path/key | value | empty/non-value | none |
| Scriptor.Config | `Set` | path/key/value | `true` | `false` | Config file mutation |
| Scriptor.Parsing | `Find` | text/pattern | matches | empty | none |
| Scriptor.Parsing | `Match` | text/pattern | match | empty/non-value | none |
| Scriptor.Parsing | `Extract` | text/pattern | extracted values | empty/non-value | none |
| Scriptor.Fences | `Find` | text | fence records | empty | none |
| Scriptor.Fences | `Extract` | text/selection | contents | empty/non-value | none |
| Scriptor.Fences | `Parse` | fence | structured interpretation | empty/non-value | none |
| Scriptor.Fences | `Convert` | fence/target format | converted value | empty/non-value | none |
| Stylus.Colors | styling operations | text/style | styled text | — | none |
| Stylus.TTY | `IsTTY` | optional stream | boolean | — | none |
| Stylus.TTY | `SupportsColor` | optional stream | boolean | — | none |
| Stylus.TTY | `GetSize` | optional stream | dimensions | empty/non-value | none |
| Stylus.Prompt | `Ask` | prompt/options | input | empty/cancel | terminal interaction |
| Stylus.Prompt | `Confirm` | prompt/default | boolean | false/cancel | terminal interaction |
| Stylus.Prompt | `Select` | prompt/options | selection | empty/cancel | terminal interaction |
| Stylus.Spinner | `Start` | optional message/options | running | — | terminal state |
| Stylus.Spinner | `Update` | message/state | updated | — | terminal state |
| Stylus.Spinner | `Stop` | optional final state | stopped | — | terminal cleanup |
| Stylus.Spinner | `IsRunning` | none | boolean | — | none |
| Livy | `Initialize` | optional path/options | active | internal failure | logging resources |
| Livy | `Shutdown` | none | stopped | internal cleanup diagnostic | resource cleanup |
| Livy | `IsInitialized` | none | boolean | — | none |
| Livy | `Info` | message/context | record | internal diagnostic | logging |
| Livy | `Debug` | message/context | record | internal diagnostic | logging |
| Livy | `Warning` | message/context | record | internal diagnostic | logging |
| Livy | `Error` | message/context | record | internal diagnostic | logging |
| Livy | `Exception` | exception/context | record | internal diagnostic | logging |
| Livy | `CreateCategory` | string name | category | internal failure | category registration |
| Livy | `GetLastFailure` | none | instance failure detail | empty/non-value | none |
| Livy.Category | `Info` | message/context | record | internal diagnostic | logging |
| Livy.Category | `Debug` | message/context | record | internal diagnostic | logging |
| Livy.Category | `Warning` | message/context | record | internal diagnostic | logging |
| Livy.Category | `Error` | message/context | record | internal diagnostic | logging |
| Livy.Category | `Exception` | exception/context | record | internal diagnostic | logging |

Candidate APIs not yet frozen are explicitly subject to design work.

---

# 22. Cross-language failure contract

| Situation | Python | C++ |
|---|---|---|
| Successful read | value | value |
| Missing/unreadable file | `None`/empty | empty `std::optional` or equivalent |
| Successful mutation | `True` | `true` |
| Expected mutation failure | `False` | `false` |
| No discovery results | empty collection | empty collection |
| Parse failure | `None`/empty | empty `std::optional` or equivalent |
| Programming/invariant failure | exception | exception |
| Internal diagnostic | Livy | Livy |
| Carmen operation history | Herodotus | Herodotus |

The two implementations should have conformance tests for these semantics.

---

# 23. Conformance principle

Auctor defines **behavior, not language syntax**.

For every shared operation:

```text
semantic contract
       ↓
 ┌─────┴─────┐
 ▼           ▼
Python      C++
```

The Python implementation should feel Pythonic.

The C++ implementation should use native C++ facilities.

They must nevertheless agree on:

- inputs
- outputs
- path/root semantics
- expected failures
- exceptions
- side effects
- history behavior
- diagnostics

---

# 24. C++ implementation requirements

The C++ implementation is planned, not initially implemented.

Requirements:

- Premake 5 project.
- GoogleTest for testing.
- `std::filesystem` for filesystem operations where appropriate.
- native STL types wherever practical.
- `nlohmann/json` for JSON.
- `spdlog` or Tracy for Livy logging; **spdlog is the current preferred general-purpose choice**, with Tracy remaining an option for future profiling/instrumentation.
- No requirement for Python interoperability.
- Same semantic API as Python.

The C++ implementation must not simply wrap a Python implementation.

---

# 25. Python implementation requirements

- Standard Python project layout under `python/`.
- `pyproject.toml`.
- Python-native casing.
- Standard library wherever practical.
- Independent tests.
- Examples under root `examples/python/`.
- No Domus-AI imports.
- No MCP imports.
- No permission/authorization dependencies.

---

# 26. History and diagnostics contract

The distinction between Livy and Herodotus is intentional.

```text
                    Carmen operation
                           │
             ┌─────────────┴─────────────┐
             │                           │
             ▼                           ▼
           Livy                       Herodotus
       detailed diagnostics       Carmen operation history
             │                           │
             ▼                           ▼
      GetLastFailure()             in-memory records
                                     │
                              optional persistence
```

Livy answers:

> **Why did the operation fail or what was recorded about it?**

Herodotus answers:

> **What Carmen operation happened, when, where, and with what outcome?**

This separation should be preserved.

---

# 27. Explicit non-goals

Auctor must not contain:

- MCP protocol functionality
- MCP server implementation
- authorization
- permission policy
- Custos integration
- Domus-AI model knowledge
- Domus-AI-specific configuration semantics
- general-purpose application Result/Error APIs
- Janus runtime behavior
- AI/model orchestration

Auctor may be used by those systems, but it must not depend on them.

---

# 28. Migration from Domus-AI

The original extraction targets remain relevant, but the destination architecture is now Auctor.

## Existing sources

### `src/Janus/main.py`

Move:

- `PrintColors`
- Janus spinner implementation

to:

```text
Auctor.Stylus.Colors
Auctor.Stylus.Spinner
```

### `src/utils.py`

Move/reimplement:

- log configuration
- JSON utilities
- configuration get/set
- pattern/string parsing
- fenced block recognition/conversion

under:

```text
Auctor.Livy
Auctor.Scriptor.JSON
Auctor.Scriptor.Config
Auctor.Scriptor.Parsing
Auctor.Scriptor.Fences
```

### `src/DomusMCP/filesystem/tools`

Use the existing implementation as a characterization source for the Carmen migration.

Refactor filesystem mechanisms into:

```text
Auctor.Carmen.Cicero
Auctor.Carmen.Ovid
Auctor.Carmen.Herodotus
```

DomusMCP can later become an adapter over Carmen.

---

# 29. Migration phases

## Phase 0 — Source characterization

Before implementation:

- inventory existing filesystem tools
- record arguments and return behavior
- identify current utility imports
- identify all Janus color/spinner uses
- identify logging configuration
- identify JSON/configuration behavior
- characterize filesystem edge cases

**Exit condition:** existing behavior is captured in tests and documentation.

## Phase 1 — Auctor foundation

Create:

- repository structure
- Python package
- C++ Premake skeleton
- root examples
- architecture/semantics documentation
- runtime lifecycle foundation

## Phase 2 — Livy

Implement:

- instance lifecycle
- runtime registration
- initialization/shutdown
- categories
- logging
- last-failure diagnostics
- orderly shutdown

## Phase 3 — Scriptor

Implement:

- JSON
- Config
- Parsing
- Fences
- extension parser design and implementation

## Phase 4 — Stylus

Move:

- Janus colors
- spinner

Implement:

- TTY
- Prompt
- remaining CLI utilities

## Phase 5 — Carmen

Implement:

- Cicero
- Ovid
- Herodotus
- root-aware paths
- operation history
- filesystem discovery
- filesystem mutations

## Phase 6 — Domus integration

Refactor Domus-AI to consume Auctor.

Potentially refactor DomusMCP into an adapter over Carmen.

No Auctor code should acquire Domus-specific dependencies.

## Phase 7 — C++ conformance implementation

Implement the same contracts under `cpp/`.

Use GoogleTest to verify semantic parity with the Python design.

## Phase 8 — Cleanup

Remove obsolete Domus-AI implementations and compatibility shims after migration is verified.

---

# 30. Open implementation decisions

These are deliberately **not** settled yet:

1. Exact Scriptor extension-parser API and descriptor.
2. Exact distinction between Herodotus `Find` and `Search`.
3. Exact `Stat` representation.
4. Exact Herodotus history record schema.
5. Exact history text serialization format.
6. Exact Livy category implementation.
7. Exact Prompt API.
8. Exact Spinner API beyond its lifecycle requirements.
9. Exact Python and C++ path types.
10. Exact persistent filenames for Livy and Herodotus.
11. Whether Livy uses spdlog exclusively or supports a backend abstraction.
12. Exact future environment-file format and remaining Runtime configuration structure.

These should be resolved during implementation design rather than guessed in the migration plan.

---

# 31. Definition of done

Auctor migration is complete when:

- [ ] Auctor is a standalone package.
- [ ] Python lives under `python/`.
- [ ] Python has `pyproject.toml`.
- [ ] C++ lives under `cpp/`.
- [ ] C++ has Premake 5.
- [ ] Root `examples/python/` and `examples/cpp/` exist.
- [ ] Cicero, Ovid, and Herodotus have independent package boundaries.
- [ ] Livy, Scriptor, and Stylus have independent package boundaries.
- [ ] Runtime initialization and shutdown work.
- [ ] Runtime aggregates namespaced package defaults through an explicit provider catalog.
- [ ] Runtime settings remain separate from process-global environment state.
- [ ] Package users can override Runtime settings in memory; file overrides use Scriptor.Config when implemented.
- [ ] Implicit initialization produces only one warning.
- [ ] Livy instances are lifecycle-managed.
- [ ] Livy supports instance-specific last-failure diagnostics.
- [ ] Livy supports external string-named categories.
- [ ] Livy accepts an optional log path.
- [ ] Herodotus accepts an optional history path.
- [ ] Herodotus keeps operation history in memory.
- [ ] Every Carmen operation produces a history record.
- [ ] Both successful and failed Carmen operations are recorded.
- [ ] Herodotus history can be represented as dictionaries.
- [ ] Herodotus history can be written as text.
- [ ] Cicero handles filesystem reading.
- [ ] Ovid handles filesystem writing/editing.
- [ ] Herodotus handles discovery and filesystem mutations.
- [ ] All Carmen APIs support optional filesystem roots.
- [ ] Auctor contains no authorization or MCP concepts.
- [ ] Auctor contains no Domus-specific configuration semantics.
- [ ] Scriptor handles JSON/configuration/parsing/fences.
- [ ] Scriptor has an extension-parsing subsystem.
- [ ] Stylus contains colors, TTY, prompting, and spinner functionality.
- [ ] TTY reports stream state, color support, and terminal dimensions with per-instance settings snapshots.
- [ ] Expected read failures return empty/non-values.
- [ ] Expected mutation failures return `false`.
- [ ] Programming failures raise/throw exceptions.
- [ ] Python and C++ conform to the same semantic API.
- [ ] Python uses Python-native casing.
- [ ] C++ uses the shared PascalCase API.
- [ ] Python has independent tests.
- [ ] C++ uses GoogleTest.
- [ ] Domus-AI can consume Auctor without Auctor importing Domus-AI.

# 32. Original Domus-AI source characterization

This section preserves the concrete source details that motivated the migration. The architecture above is the redesigned destination; this section records what actually exists in Domus-AI and therefore what must be accounted for during implementation.

Primary sources reviewed:

- `src/Janus/main.py`
- `src/utils.py`
- Domus-AI project documentation
- The repository's current architecture and subsystem descriptions

The current Domus-AI documentation describes the project as a modular local-AI development/testing environment. It identifies Janus as the CLI, configuration, diagnostics, paths, and runtime-lifecycle subsystem, while MCP implementations live under `src/DomusMCP`. citeturn1view4turn0view2

Auctor must extract only the reusable mechanisms from these sources. It must **not** inherit Janus's model/runtime responsibilities, Domus-AI configuration semantics, Custos permissions, or MCP behavior.

## 32.1 `src/Janus/main.py`

The current Janus file is approximately 1,067 lines of Python source and contains the CLI/chat implementation. The relevant Auctor material is concentrated around its terminal presentation and spinner functionality. citeturn0view0

### `PrintColors`

Janus currently defines `PrintColors` locally in `handle_chat()`.

The existing constants are:

```python
class PrintColors:
    HEADER = '\033[95m'
    FAIL = '\033[91m'
    WARNING = '\033[93m'
    OKGREEN = '\033[92m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKYELLOW = '\033[93m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    ITALICS = '\033[3m'
    UNDERLINE = '\033[4m'
```

These constants are used throughout the chat UI for headers, errors, warnings, status output, tool output, user prompts, model output, italics, and terminal reset sequences. For example, Janus uses `OKCYAN`/`OKGREEN` for filesystem-tool status output and `HEADER`, `OKYELLOW`, `OKGREEN`, and `OKBLUE` for chat presentation. citeturn2view1

### Migration destination

Move the semantic responsibility to:

```text
Auctor.Stylus.Colors
```

The initial migration should preserve the existing ANSI values and their recognizable names/semantics so Janus output does not change unnecessarily.

The redesign may subsequently provide higher-level color/styling functions, but the migration must first preserve the existing capability.

### Janus spinner

Janus also contains a private `_Spinner` implementation immediately before the chat handler.

The existing implementation has:

- a sequence of nine spinner frames:
  ```python
  _FRAMES = [
      "[= ]", "[== ]", "[=== ]", "[==== ]", "[=====]",
      "[ ====]", "[ ===]", "[ ==]", "[ =]"
  ]
  ```
- configurable message
- configurable interval, defaulting to `0.08`
- configurable color and reset sequence
- a `threading.Event` stop signal
- a daemon `threading.Thread`
- a `_spin()` loop using `itertools.cycle`
- `start()` that is safe to call when already running
- `stop()` that sets the event, joins the thread with a one-second timeout, clears the thread reference, and clears the terminal line
- context-manager support through `__enter__` and `__exit__`

The existing implementation writes frames using carriage returns and flushes stdout. It deliberately clears its own line when stopped so the next output does not append to the spinner. citeturn2view2

### Migration destination

Move the spinner capability to:

```text
Auctor.Stylus.Spinner
```

The migration must preserve the important behavioral properties:

1. Background animation is supported.
2. `start()` is safe to call while already running.
3. `stop()` is safe to call when not running.
4. Stopping waits for the worker thread to terminate.
5. The current line is cleared on stop.
6. Context-manager usage is supported.
7. Terminal output is flushed.
8. The implementation does not leave the terminal in a visibly corrupted state.

The Python implementation may use the existing threading approach initially. The cross-language contract should describe spinner lifecycle semantics rather than require a particular threading implementation.

### Janus usage relevant to migration

Janus constructs the spinner while handling a model response:

```python
spinner = _Spinner(
    f"{model} is thinking",
    color=PrintColors.OKCYAN,
    endc=PrintColors.ENDC,
)
```

and uses it as a context manager around the model call.

Janus also temporarily stops the active spinner before printing tool-call output and restarts it afterward. This is important behavioral context for the Stylus migration: a spinner must be externally stoppable and restartable without losing its configuration. citeturn2view1turn2view2

---

# 33. Original `src/utils.py`

`src/utils.py` is explicitly described as a collection of shared helpers for the Domus-AI subsystems. Its source comment says it lives outside any one subsystem because logging configuration and JSON loading are cross-cutting concerns. citeturn1view2

The current file is approximately 88 lines.

Its relevant implementation contains:

- `DEFAULT_LOG_FORMAT`
- `_logging_configured`
- `configure_logging`
- `load_json`

It also contains the original TODOs that directly motivated Scriptor and Livy.

## 33.1 Existing TODO inventory

The source currently calls for:

1. Incorporating PrintColor handling from Janus for consistent output formatting.
2. Creating an error struct with an error symbol and message.
3. Creating a success struct with a success symbol and message.
4. Creating a generic error-handling mechanism across subsystems.
5. Creating a function to read a configuration file for a specific value/key.
6. Creating a function to write a configuration value to a file.
7. Creating a function to parse a string for specific patterns/values.
8. Creating a function to convert a fenced text block into another format, with JSON object → Python dictionary given as an example.
9. Abstracting logging into a centralized logging class.

These TODOs are visible directly in the current source. citeturn1view2turn1view3

### Auctor disposition of those TODOs

| Original TODO | Auctor destination | Decision |
|---|---|---|
| PrintColor handling | Stylus.Colors | Implement |
| Error struct | Internal Livy diagnostics only | Do **not** expose public Result/Error API |
| Success struct | Internal diagnostics if useful | Do **not** expose public Result/Error API |
| Generic error mechanism | Internal Auctor infrastructure | Do **not** expose a general public error framework |
| Read configuration value | Scriptor.Config | Implement |
| Write configuration value | Scriptor.Config | Implement |
| Parse patterns/values | Scriptor.Parsing | Implement |
| Fenced-block conversion | Scriptor.Fences | Implement |
| Centralized logging class | Livy | Implement as an actual object/system |

This is an intentional redesign of the original TODOs rather than a literal implementation of them.

---

# 34. Existing logging configuration

The current source defines:

```python
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

_logging_configured = False
```

and:

```python
def configure_logging(
    level: int = logging.INFO,
    fmt: str = DEFAULT_LOG_FORMAT
) -> None:
    ...
```

The implementation:

1. Checks the module-level `_logging_configured` flag.
2. Returns immediately if logging was already configured.
3. Calls:
   ```python
   logging.basicConfig(level=level, format=fmt)
   ```
4. Marks `_logging_configured = True`.

The source documentation explicitly states that the helper is intended to configure the root logger once for the process and that multiple subsystems may call it defensively without coordinating which one calls first. It also says the helper exists to keep formatting consistent rather than having modules call `logging.basicConfig()` independently. citeturn2view0

### Auctor migration

This becomes the basis for:

```text
Auctor.Livy
```

but **not** as a direct one-function replacement.

Livy should provide:

- an actual Livy object
- initialization/shutdown
- instance lifecycle management
- categories
- logging/accounting methods
- instance-specific last-failure information
- future compatibility with worker-thread logging

The existing default format should be preserved as a compatibility reference for the initial Python implementation unless the finalized Livy format intentionally changes it.

The old process-global `_logging_configured` flag should not simply be copied into Auctor. Runtime and Livy lifecycle management replace that simplistic mechanism.

---

# 35. Existing JSON utility

The current source defines:

```python
def load_json(
    path: Path,
    default: Any = None,
    logger: Optional[logging.Logger] = None
) -> Any:
```

Its documented purpose is handling the common case of a configuration file that may not exist yet or may be malformed. citeturn2view0

Its current behavior is:

### Path normalization

The supplied path is converted with:

```python
path = Path(path)
```

### Missing file

If the path does not exist:

- an optional warning is emitted through the supplied logger
- `default` is returned

The current warning is:

```text
<filename> not found at <path>
```

### JSON parsing

The file is opened in text mode and parsed with:

```python
json.load(f)
```

### Malformed JSON

A `json.JSONDecodeError` is caught.

If a logger is supplied, the current implementation emits an error containing the filename and parse exception.

Then `default` is returned.

### Other loading failures

A general `Exception` is also caught.

If a logger is supplied, an error is emitted.

Then `default` is returned.

The source explicitly documents that `default` can be `{}` or `[]` when callers need a particular empty structure rather than `None`. citeturn2view0

## Auctor migration

This behavior becomes part of the Scriptor JSON semantics, but with the new Auctor architecture:

```text
Scriptor.JSON.Parse
Scriptor.JSON.Serialize
Cicero.ReadJSON
Ovid.WriteJSON
```

The old `load_json()` should not be copied verbatim.

Instead:

```text
Cicero.ReadJSON
    ↓
Cicero filesystem read
    ↓
Scriptor.JSON.Parse
    ↓
structured value / empty failure
```

Detailed failure information belongs to internal Livy.

The public API follows the agreed Auctor failure contract rather than exposing the old logger parameter.

---

# 36. Original configuration requirements

The current `utils.py` TODO explicitly calls for:

> a function to read a configuration file for a specific value or key

and:

> a function to write a configuration value to a file.

The agreed Auctor form is:

```text
Scriptor.Config.Get(path, key)
Scriptor.Config.Set(path, key, value)
```

For example:

```python
Config.Get("config.json", "model.name")
Config.Set("config.json", "model.name", "foo")
```

Auctor must remain format/configuration-semantics agnostic.

It must not assume that `model.name`, `temperature`, or any other key has Domus-AI meaning.

---

# 37. Original parsing requirement

The current TODO asks for a function to parse a string for specific patterns or values. citeturn1view3

The agreed Auctor design expands this into:

```text
Scriptor.Parsing
├── Find
├── Match
└── Extract
```

The parser is the underlying recognition layer.

Fences builds on it:

```text
Scriptor.Fences
├── Find
├── Extract
├── Parse
└── Convert
```

This preserves the intent of the original TODO while giving the feature a reusable architecture.

---

# 38. Original fenced-block requirement

The current TODO specifically describes converting a fenced block of text into another format and gives a JSON-object-to-Python-dictionary example. citeturn1view3

The agreed Auctor design is:

```text
fenced text
    ↓
Scriptor.Fences
    ↓
Scriptor.Parsing recognizes fence
    ↓
language/format identified
    ↓
appropriate Scriptor converter/parser
    ↓
structured value
```

Fences therefore does not need to contain independent JSON logic.

For example:

```text
```json
{"name": "Auctor"}
```
```

should be recognizable by Fences, while JSON interpretation belongs to `Scriptor.JSON`.

---

# 39. Relationship to current Domus-AI architecture

The current Domus-AI documentation identifies:

- Janus as CLI/configuration/diagnostics/path/runtime infrastructure.
- Custos as MCP permissions/client/confirmation boundaries.
- DomusMCP as the location of MCP server implementations and bundled configuration. citeturn0view2

The Auctor migration intentionally separates the reusable portions from those responsibilities.

```text
Current Domus-AI
─────────────────────────────────────
Janus
 ├── PrintColors ───────────────┐
 ├── Spinner ───────────────────┤
 └── runtime/logging concerns   │
                                ▼
utils.py                    Auctor.Stylus
 ├── logging ─────────────── Auctor.Livy
 ├── JSON ───────────────── Auctor.Scriptor.JSON
 ├── config TODO ─────────── Auctor.Scriptor.Config
 ├── parsing TODO ────────── Auctor.Scriptor.Parsing
 └── fences TODO ─────────── Auctor.Scriptor.Fences

DomusMCP filesystem tools ──── Auctor.Carmen
                                 ├── Cicero
                                 ├── Ovid
                                 └── Herodotus
```

The extraction must be performed by **reimplementation/refactoring around the new contracts**, not by moving Domus-specific imports into Auctor.

---

# 40. Source-to-destination migration matrix

| Existing source | Existing mechanism | Auctor destination | Migration action |
|---|---|---|---|
| `Janus/main.py` | `PrintColors` | `Stylus.Colors` | Extract constants/semantics |
| `Janus/main.py` | `_Spinner` | `Stylus.Spinner` | Extract and generalize lifecycle |
| `utils.py` | `DEFAULT_LOG_FORMAT` | `Livy` | Preserve as initial compatibility reference |
| `utils.py` | `configure_logging` | `Livy` | Replace with instance/runtime lifecycle |
| `utils.py` | `load_json` | `Scriptor.JSON` + `Cicero` | Separate filesystem access from parsing |
| `utils.py` | config TODO | `Scriptor.Config` | Implement generic key/path access |
| `utils.py` | pattern TODO | `Scriptor.Parsing` | Implement reusable recognition |
| `utils.py` | fenced TODO | `Scriptor.Fences` | Implement recognition + format delegation |
| `utils.py` | generic error TODO | internal Livy/Auctor infrastructure | Do not expose public error framework |
| `utils.py` | generic success TODO | internal infrastructure if needed | Do not expose public Result framework |
| `DomusMCP/filesystem/tools` | filesystem reads | `Carmen.Cicero` | Characterize and reimplement |
| `DomusMCP/filesystem/tools` | filesystem writes | `Carmen.Ovid` | Characterize and reimplement |
| `DomusMCP/filesystem/tools` | discovery/operations | `Carmen.Herodotus` | Characterize and reimplement |
| Carmen operations | no unified operation history | `Herodotus.History` | Add success/failure operation ledger |

---

# 41. Important source-compatibility requirements

The first Auctor implementation should preserve useful behavior from the existing code unless the new semantic contract deliberately supersedes it.

In particular:

- Preserve Janus's existing color meanings.
- Preserve spinner start/stop behavior.
- Preserve spinner line cleanup.
- Preserve spinner context-manager behavior in Python.
- Preserve the existing JSON utility's tolerant handling of missing/malformed files.
- Preserve configurable default JSON values where appropriate.
- Preserve the existing logging format as a compatibility reference.
- Preserve the principle that logging configuration can safely be initialized more than once.
- Preserve filesystem behavior discovered during characterization of the existing DomusMCP tools.
- Add Herodotus history without requiring callers to manually record operations.

Where the new Auctor contract differs from the existing implementation, the Auctor contract wins and the migration tests should document the intentional difference.

---

# 42. Documentation evidence and package context

The current Domus-AI documentation describes the project as a modular local-AI environment and states that it can be used as a package or standalone development tool. It also describes installation through the repository's Python package and identifies the subsystem API documentation as the location for subsystem responsibilities and usage. citeturn0view2

This matters for the migration because Auctor should preserve the useful philosophy of modular, independently consumable subsystems while removing Domus-AI-specific responsibilities.

Auctor should therefore be independently installable and usable without:

- Ollama
- Domus-AI
- Janus
- Custos
- MCP
- DomusData
- DomusMCP

---

# 43. Source-review verification checklist

Before implementation begins, verify the following against the current repository:

- [ ] `PrintColors` constants are characterized.
- [ ] All Janus spinner behavior is characterized.
- [ ] All current `configure_logging` behavior is characterized.
- [ ] `DEFAULT_LOG_FORMAT` is captured.
- [ ] `load_json` missing-file behavior is captured.
- [ ] `load_json` malformed-JSON behavior is captured.
- [ ] `load_json` logger behavior is captured.
- [ ] All existing `utils.py` TODOs are mapped to Auctor components.
- [ ] All filesystem tools under `src/DomusMCP/filesystem/tools` are inventoried.
- [ ] Filesystem tool arguments and return behavior are captured.
- [ ] Filesystem edge cases are represented in tests.
- [ ] Existing Janus callers of colors and spinner are identified.
- [ ] Existing Domus-AI callers of `utils.py` helpers are identified.
- [ ] Auctor imports contain no Domus-AI dependencies.
- [ ] Migration does not accidentally transfer MCP or permission semantics into Carmen.