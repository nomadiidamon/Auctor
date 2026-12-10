"""
@example config_json_05_workflow.py
Read, edit, and read back: each edit returns new content for the next step.
"""

import json

from Auctor.Scriptor.Config.JSON import add_entry, get_value, remove_entry, set_value

content = '{\n  "name": "draft",\n  "enabled": false\n}\n'

print("name before:", get_value(content, "name"))
content = set_value(content, "name", "release")
content = add_entry(content, "version", 2)
content = remove_entry(content, "enabled")

print("final content:")
print(content, end="")
print("name after:", get_value(content, "name"))
print("still valid JSON:", json.loads(content))
