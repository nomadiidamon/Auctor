"""
@example yaml_02_serialize.py
Serialize values as block-style YAML, keeping key order and non-ASCII text readable.
"""

from Auctor.Scriptor.YAML import serialize_yaml

value = {
    "zebra": 1,
    "apple": [1, 2, {"deep": True}],
    "name": "Caf\u00e9",
    "empty_list": [],
    "empty_map": {},
    "none": None,
}

print("block style, insertion order kept:")
print(serialize_yaml(value), end="")

# Scalars serialize without YAML's document-end marker.
print("scalar:", repr(serialize_yaml(42)))
print("string:", repr(serialize_yaml("hello")))

# Strings that would be read back as another type are quoted.
print("ambiguous strings:")
print(serialize_yaml({"a": "123", "b": "true", "c": "null"}), end="")
