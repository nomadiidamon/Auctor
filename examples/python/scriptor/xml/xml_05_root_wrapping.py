"""
@example xml_05_root_wrapping.py
A mapping with exactly one non-list entry supplies the root; anything else is wrapped in <root>.
"""

from Auctor.Scriptor.XML import serialize_xml

samples = {
    "one entry becomes the root": {"a": 1},
    "two entries are wrapped": {"a": 1, "b": 2},
    "a list value is wrapped": {"a": [1, 2]},
    "a top-level list": [1, 2],
    "a scalar": "hi",
    "a number": 42,
    "empty mapping": {},
}

for label, data in samples.items():
    print(f"--- {label}")
    print(serialize_xml(data), end="")
