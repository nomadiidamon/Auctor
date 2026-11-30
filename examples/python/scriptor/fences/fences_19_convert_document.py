"""
@example fences_19_convert_document.py
Convert every convertible fence in a document; prose, code fences, and unrecognized blocks stay put.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_fences

document = """\
# Report

Settings:

```json
{"a": {"b": 1}}
```

A script:

```python
import os
```

Notes:

```text
plain words
```

Unlabelled and undetectable:

```
mystery words
```

Already INI:

```ini
[s]
k = v
```
"""

print(convert_fences(document, FenceFormat.INI))

print("--- to TEXT, everything with a known format is relabelled")
print(convert_fences(document, FenceFormat.TEXT))
