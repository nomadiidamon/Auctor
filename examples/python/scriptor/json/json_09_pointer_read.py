"""
@example json_09_pointer_read.py
Read nested values with RFC 6901 JSON Pointers.
"""

from Auctor.Scriptor.JSON import get_pointer

document = {
    "settings": {"enabled": True, "paths": ["/usr", "/opt"]},
    "a/b": {"~key": "escaped"},
    "": "empty key",
}

print("nested object:", get_pointer(document, "/settings/enabled"))
print("list index:", get_pointer(document, "/settings/paths/1"))
print("whole document:", get_pointer(document, "") is document)

# '/' inside a key is written ~1 and '~' is written ~0.
print("escaped tokens:", get_pointer(document, "/a~1b/~0key"))
print("empty key:", get_pointer(document, "/"))

for label, pointer in {
    "missing key": "/settings/missing",
    "index out of range": "/settings/paths/5",
    "leading zero index": "/settings/paths/01",
    "bad escape": "/a~2b",
    "no leading slash": "settings",
    "through a scalar": "/settings/enabled/deeper",
}.items():
    try:
        get_pointer(document, pointer)
    except (KeyError, IndexError, ValueError, TypeError) as error:
        print(f"{label}: {type(error).__name__}")
