"""
@example xml_10_typed_values.py
Pass decode and encode callbacks to keep value types across a round trip.
"""

import json

from Auctor.Scriptor.Fences import FenceFormat, convert_content
from Auctor.Scriptor.XML import parse_xml, serialize_xml

data = {"a": {"@v": 1, "n": 3, "f": 1.5, "b": False, "z": None, "s": "int:5", "e": "", "l": ["x", 2, True]}}

untyped = convert_content(json.dumps(data), FenceFormat.XML)
print("untyped XML:")
print(untyped, end="")
print("untyped back to JSON (all strings):")
print(convert_content(untyped, FenceFormat.JSON, source=FenceFormat.XML), end="")

typed = convert_content(json.dumps(data), FenceFormat.XML, typed=True)
print("typed XML (markers on non-string values):")
print(typed, end="")

back = json.loads(convert_content(typed, FenceFormat.JSON, source=FenceFormat.XML, typed=True))
print("typed round trip equal:", back == data)

# The callbacks are available directly for custom conventions.
print("custom decode:", parse_xml("<a><n>5</n></a>", decode=lambda text: text.upper() + "!"))
print("custom encode:", serialize_xml({"a": 5}, encode=lambda value: f"<{value}>"), end="")
