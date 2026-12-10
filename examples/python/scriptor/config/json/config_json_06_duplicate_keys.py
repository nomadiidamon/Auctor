"""
@example config_json_06_duplicate_keys.py
Duplicate keys: readers see the last value, so edits target the last occurrence.
"""

from Auctor.Scriptor.Config.JSON import add_entry, get_value, remove_entry, set_value

content = '{"a": 1, "b": 0, "a": 2}'

print("get_value sees:", get_value(content, "a"))
print("set_value changes the last:", set_value(content, "a", 3))
print("remove_entry removes every one:", remove_entry(content, "a"))

try:
    add_entry(content, "a", 9)
except KeyError as error:
    print("add_entry on an existing key: KeyError", error)
