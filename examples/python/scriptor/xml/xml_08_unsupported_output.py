"""
@example xml_08_unsupported_output.py
Output that XML cannot express raises UnsupportedOperationError: bad names, nested lists, non-scalars.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.XML import serialize_xml

for label, data in {
    "space in a tag": {"a b": 1},
    "space in a child tag": {"a": {"b c": 1}},
    "bad attribute name": {"a": {"@bad name": 1}},
    "tag starting with a digit": {"1a": 1},
    "nested lists": {"a": {"b": [[1]]}},
    "arbitrary object": {"a": {"b": object()}},
    "set": {"a": {1, 2}},
}.items():
    try:
        serialize_xml(data)
    except UnsupportedOperationError as error:
        print(f"{label}: {error}")

# Names with dots, dashes, and underscores are fine.
print(serialize_xml({"my-tag.v2_x": 1}), end="")
