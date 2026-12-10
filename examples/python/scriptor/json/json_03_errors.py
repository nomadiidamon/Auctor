"""
@example json_03_errors.py
Malformed JSON keeps the standard decoder error, including its position.
"""

import json

from Auctor.Scriptor.JSON import parse_json

for label, content in {
    "trailing comma": '{"a": 1,}',
    "single quotes": "{'a': 1}",
    "empty text": "",
    "unterminated": '{"a": ',
}.items():
    try:
        parse_json(content)
    except json.JSONDecodeError as error:
        print(f"{label}: line {error.lineno}, column {error.colno} - {error.msg}")
