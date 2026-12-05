# Auctor Utilities

Auctor Utilities is a standalone Python library for diagnostics, filesystem operations, data processing, and terminal interaction.

## Install

```sh
python -m pip install auctor-utils
```

The distribution is named `auctor-utils`; import it as `Auctor`:

```python
from Auctor import __version__
```

Python 3.10 or newer is required.

## Documentation

The full documentation is published at [nomadiidamon.github.io/Auctor](https://nomadiidamon.github.io/Auctor/).

### Components

| Component | Purpose | Python status | Reference |
|---|---|---|---|
| Runtime | Package environment defaults and in-memory settings | Defaults aggregation implemented; wider lifecycle planned | [Runtime](https://nomadiidamon.github.io/Auctor/runtime.html) |
| Livy | Logging, categories, diagnostics, and last-failure tracking | Implemented | [Livy](https://nomadiidamon.github.io/Auctor/livy.html) |
| Carmen.Herodotus | Filesystem discovery, mutation, and operation history | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Herodotus](https://nomadiidamon.github.io/Auctor/herodotus.html) |
| Carmen.Cicero | Reading files | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Cicero](https://nomadiidamon.github.io/Auctor/cicero.html) |
| Carmen.Ovid | Writing and editing files | Implemented | [Carmen](https://nomadiidamon.github.io/Auctor/carmen.html), [Ovid](https://nomadiidamon.github.io/Auctor/ovid.html) |
| Scriptor | In-memory JSON, configuration (JSON, INI, ENV), format detection, fenced-block conversion, and line reading | Implemented; parsing patterns planned | [Scriptor](https://nomadiidamon.github.io/Auctor/scriptor.html) |
| Stylus | Colors, TTY detection, prompts, and spinners | Implemented | [Stylus](https://nomadiidamon.github.io/Auctor/stylus.html) |

### Project pages

| Page | Covers |
|---|---|
| [Architecture](https://nomadiidamon.github.io/Auctor/architecture.html) | Components, boundaries, repository layout, and implementation status |
| [Concepts](https://nomadiidamon.github.io/Auctor/concepts.html) | Language-independent design and cross-language API approach |
| [Semantics](https://nomadiidamon.github.io/Auctor/semantics.html) | Failure values, programming errors, and diagnostic responsibilities |
| [Contributing](https://nomadiidamon.github.io/Auctor/contributing.html) | Development setup and contribution guidelines |
