"""
@example yaml_01_parse.py
Parse YAML into Python values (requires PyYAML).
"""

from Auctor.Scriptor.YAML import parse_yaml

document = """\
name: Auctor
version: 2
ratio: 1.5
enabled: true
nothing: null
released: 2024-01-31
tags:
  - alpha
  - beta
nested:
  key: value
text: |
  line one
  line two
"""

for key, value in parse_yaml(document).items():
    print(f"{key}: {value!r} ({type(value).__name__})")

print("top-level list:", parse_yaml("- 1\n- 2\n"))
print("flow style:", parse_yaml("{a: 1, b: [x, y]}"))
print("empty document:", parse_yaml(""))
print("anchors and aliases:", parse_yaml("base: &b {x: 1}\ncopy: *b\n"))
