"""
@example fences_11_convert_json_lines.py
JSON Lines conversion: arrays become one record per line, and a single value becomes one record.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_content

lines = convert_content('[{"a": 1}, {"a": 2}]', FenceFormat.JSON_LINES)
print("array -> JSON Lines:")
print(lines, end="")

print("JSON Lines -> JSON:")
print(convert_content(lines, FenceFormat.JSON, source=FenceFormat.JSON_LINES), end="")

print("single object -> JSON Lines:")
print(convert_content('{"a": 1}', FenceFormat.JSON_LINES), end="")

# Blank lines between records are ignored.
print("blank lines ignored:")
print(convert_content('{"a": 1}\n\n{"b": 2}\n', FenceFormat.JSON, source="jsonl"), end="")
