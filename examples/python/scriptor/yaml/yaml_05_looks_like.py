"""
@example yaml_05_looks_like.py
looks_like accepts only non-empty mappings and sequences, so plain text is not mistaken for YAML.
"""

from Auctor.Scriptor.YAML import TAGS, looks_like

print("fence tags:", sorted(TAGS))

samples = {
    "mapping": "a: 1\n",
    "sequence": "- a\n- b\n",
    "flow mapping": "{a: 1}",
    "plain sentence": "just some words",
    "bare number": "42",
    "quoted string": '"hello"',
    "empty": "",
    "empty mapping": "{}",
    "empty list": "[]",
    "invalid": "a: [1, 2",
}

for label, content in samples.items():
    print(f"{label}: {looks_like(content)}")
