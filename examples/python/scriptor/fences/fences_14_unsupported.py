"""
@example fences_14_unsupported.py
Data that a format cannot hold raises UnsupportedOperationError instead of being dropped.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content

cases = {
    "list to ENV": ('[1, 2]', FenceFormat.ENV),
    "nested list to ENV": ('{"a": [1]}', FenceFormat.ENV),
    "three levels to INI": ('{"a": {"b": {"c": 1}}}', FenceFormat.INI),
    "list to INI": ('[1, 2]', FenceFormat.INI),
    "multiline value to ENV": ('{"a": "line\\nbreak"}', FenceFormat.ENV),
    "value with both quote kinds to ENV": ('{"a": "it\'s \\"both\\""}', FenceFormat.ENV),
    "carriage return to ENV": ('{"a": "x\\ry"}', FenceFormat.ENV),
    "invalid ENV name": ('{"bad key": 1}', FenceFormat.ENV),
    "nested list to XML": ('{"a": [[1]]}', FenceFormat.XML),
    "invalid XML name": ('{"bad name": 1}', FenceFormat.XML),
    "control character to XML": ('{"a": "x\\u0001y"}', FenceFormat.XML),
}

for label, (content, target) in cases.items():
    try:
        convert_content(content, target)
    except UnsupportedOperationError as error:
        print(f"{label}: {error}")
