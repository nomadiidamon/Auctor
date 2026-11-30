"""
@example config_json_03_add_layouts.py
New entries follow the object's own layout: compact, multiline, or empty.
"""

from Auctor.Scriptor.Config.JSON import add_entry

samples = {
    "compact": '{"a": 1}',
    "compact with trailing newline": '{"a": 1}\n',
    "multiline": '{\n  "a": 1\n}\n',
    "tab indented": '{\n\t"a": 1\n}',
    "crlf multiline": '{\r\n  "a": 1\r\n}\r\n',
    "empty": "{}",
    "empty multiline": "{\n}\n",
}

for label, content in samples.items():
    print(f"--- {label}")
    print(repr(add_entry(content, "b", 2)))
