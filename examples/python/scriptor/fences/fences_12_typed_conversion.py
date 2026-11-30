"""
@example fences_12_typed_conversion.py
typed=True keeps value types in INI and ENV by writing a marker prefix such as int: or bool:.
"""

import json

from Auctor.Scriptor.Fences import FenceFormat, convert_content

data = {"count": 3, "ratio": 1.5, "flag": True, "nothing": None, "tags": ["a", "b"], "name": "plain"}
text = json.dumps(data)

print("untyped ENV loses types:")
print(convert_content(json.dumps({"count": 3, "flag": True}), FenceFormat.ENV), end="")

env = convert_content(text, FenceFormat.ENV, typed=True)
print("typed ENV:")
print(env, end="")

back = convert_content(env, FenceFormat.JSON, source=FenceFormat.ENV, typed=True)
print("typed round trip is lossless:", json.loads(back) == data)

# Plain strings stay unmarked; a string that looks like a marker is escaped with str:.
escaped = convert_content(json.dumps({"s": "int:5"}), FenceFormat.INI, typed=True)
print("marker-looking string:")
print(escaped, end="")
print("decodes back to a string:", json.loads(convert_content(escaped, "json", source="ini", typed=True)))

# Without typed=True, markers are just text.
print("markers ignored when untyped:", json.loads(convert_content("a=int:1\n", "json", source="env")))
