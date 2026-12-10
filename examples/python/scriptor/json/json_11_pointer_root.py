"""
@example json_11_pointer_root.py
An empty pointer addresses the whole document: replacing returns the new value, removing is refused.
"""

from Auctor.Scriptor.JSON import add_pointer, set_pointer, remove_pointer

document = {"old": True}

# The root cannot be changed in place, so the caller keeps the returned value.
replaced = set_pointer(document, "", {"new": True})
print("set_pointer root:", replaced)
print("original object untouched:", document)

print("add_pointer root:", add_pointer(document, "", [1, 2]))

try:
    remove_pointer(document, "")
except ValueError as error:
    print("remove_pointer root:", error)

# Editing below the root returns the same document for convenient chaining.
print("returns the document:", set_pointer(document, "/old", False) is document)
