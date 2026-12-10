"""
@example json_01_parse_serialize.py
Turn JSON text into Python values and back again.
"""

from Auctor.Scriptor.JSON import parse_json, serialize_json

value = parse_json('{"name": "Auctor", "tags": ["a", "b"], "ratio": 1.5, "on": true, "none": null}')
print("parsed:", value)
print("types:", {key: type(item).__name__ for key, item in value.items()})

print("compact:", serialize_json(value))
print("sorted:", serialize_json(value, sort_keys=True))
print("indented:")
print(serialize_json({"a": [1, 2], "b": {"c": None}}, indent=2))

# bytes and bytearray are accepted for parsing too.
print("from bytes:", parse_json(b'{"ok": true}'))
