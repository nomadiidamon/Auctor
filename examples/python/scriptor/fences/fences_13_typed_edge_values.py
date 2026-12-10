"""
@example fences_13_typed_edge_values.py
Typed conversion handles awkward values: multiline strings, special floats, apostrophes, and dates.
"""

import json

from Auctor.Scriptor.Fences import FenceFormat, convert_content

data = {"multiline": "a\nb", "big": 1e300, "negative_zero": -0.0, "inf": float("inf"), "quote": ["it's"]}
env = convert_content(json.dumps(data), FenceFormat.ENV, typed=True)
print("typed ENV:")
print(env, end="")

back = json.loads(convert_content(env, FenceFormat.JSON, source=FenceFormat.ENV, typed=True))
print("round trip equal:", back == data)

# YAML dates have no JSON or ENV type, so they travel as ISO text.
print("YAML date -> ENV:", convert_content("when: 2024-01-31\n", FenceFormat.ENV, source=FenceFormat.YAML).strip())
print("YAML date -> typed INI:")
print(convert_content("when: 2024-01-31\n", FenceFormat.INI, source=FenceFormat.YAML, typed=True), end="")
