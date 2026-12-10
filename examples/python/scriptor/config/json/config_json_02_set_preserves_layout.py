"""
@example config_json_02_set_preserves_layout.py
Replace a value without rewriting whitespace, ordering, or neighbouring values.
"""

from Auctor.Scriptor.Config.JSON import set_value

content = '{\n  "first" : 1,\n  "enabled" : false,\n  "last": [ 1,   2 ]\n}\n'

updated = set_value(content, "enabled", True)
print("original:")
print(content, end="")
print("updated:")
print(updated, end="")

# The input string is never changed; a new string is returned.
print("input untouched:", content.count("false") == 1)

# New values are written as compact standard JSON.
print(set_value(content, "last", {"ok": [1, 2]}), end="")
