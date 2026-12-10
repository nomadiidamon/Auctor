"""
@example fences_15_name_collisions.py
Conversions refuse to merge or corrupt data: collisions and unsafe INI names are rejected.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content

cases = {
    "top-level value beside a DEFAULT section": ('{"DEFAULT": {"a": "1"}, "x": 2}', FenceFormat.INI),
    "'a' nested and 'a__b' flat": ('{"a": {"b": 1}, "a__b": 2}', FenceFormat.ENV),
    "INI key containing '='": ('{"s": {"a=b": "1"}}', FenceFormat.INI),
    "INI key containing a newline": ('{"s": {"a\\nb": "1"}}', FenceFormat.INI),
    "INI section containing ']'": ('{"s]x": {"a": "1"}}', FenceFormat.INI),
    "INI key starting with '#'": ('{"s": {"#a": "1"}}', FenceFormat.INI),
}

for label, (content, target) in cases.items():
    try:
        convert_content(content, target)
    except UnsupportedOperationError as error:
        print(f"{label}: {error}")

# Without a collision the same shapes convert normally.
print(convert_content('{"DEFAULT": {"a": "1"}}', FenceFormat.INI), end="")
