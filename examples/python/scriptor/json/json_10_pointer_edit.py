"""
@example json_10_pointer_edit.py
Replace, add, and remove nested values by pointer, including list insertion and append.
"""

from Auctor.Scriptor.JSON import add_pointer, remove_pointer, set_pointer

document = {"settings": {"enabled": False}, "items": ["a", "c"]}

set_pointer(document, "/settings/enabled", True)
print("set_pointer:", document["settings"])

# add_pointer creates a new object member...
add_pointer(document, "/settings/mode", "fast")
# ...inserts into a list at an index...
add_pointer(document, "/items/1", "b")
# ...or appends when the token is '-'.
add_pointer(document, "/items/-", "d")
print("after adds:", document)

print("remove_pointer returned:", remove_pointer(document, "/items/0"))
print("remove_pointer returned:", remove_pointer(document, "/settings/mode"))
print("after removes:", document)

# set_pointer replaces only what exists; it does not create.
try:
    set_pointer(document, "/settings/missing", 1)
except KeyError as error:
    print("set missing member: KeyError", error)

try:
    set_pointer(document, "/items/9", 1)
except IndexError as error:
    print("set past the end:", error)
