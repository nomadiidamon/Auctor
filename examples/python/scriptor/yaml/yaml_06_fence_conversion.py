"""
@example yaml_06_fence_conversion.py
Convert between YAML and the other data formats, in content and inside documents.
"""

import json

from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences, detect_fence_format, find_fences

yaml_text = "name: Auctor\nitems:\n  - a\n  - b\n"

as_json = convert_content(yaml_text, FenceFormat.JSON)
print("YAML -> JSON:")
print(as_json, end="")
print("JSON -> YAML:")
print(convert_content(as_json, FenceFormat.YAML), end="")

print("YAML -> XML:")
print(convert_content("config:\n  key: value\n", FenceFormat.XML, source=FenceFormat.YAML), end="")

# Both yaml and yml tags are recognized, and a block already in YAML is untouched.
document = "```yml\na:   1\n```\n```json\n{\"b\": 2}\n```\n"
print("document to YAML:")
print(convert_fences(document, FenceFormat.YAML), end="")

(fence,) = find_fences("```yml\nanything\n```\n")
print("yml tag:", detect_fence_format(fence).value)

# YAML-only values become JSON-compatible text when possible.
print("date to JSON:", json.loads(convert_content("when: 2024-01-31\n", "json", source="yaml")))
