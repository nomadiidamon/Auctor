"""
@example json_07_add_and_remove.py
Add and remove single entries; adding never replaces and removing returns the old value.
"""

from Auctor.Scriptor.JSON import add_entry, remove_entry

config = {"a": 1}

add_entry(config, "b", 2)
print("after add:", config)

try:
    add_entry(config, "a", 99)
except KeyError as error:
    print("add existing key: KeyError", error, "- value kept:", config["a"])

removed = remove_entry(config, "b")
print("removed value:", removed)
print("after remove:", config)

try:
    remove_entry(config, "b")
except KeyError as error:
    print("remove missing key: KeyError", error)
