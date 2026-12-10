"""
@example json_06_set_and_rename.py
Change a value or rename a key in place.
"""

from Auctor.Scriptor.JSON import set_key, set_value

config = {"name": "draft", "version": 1}

set_value(config, "name", "release")
set_value(config, "created", "today")  # set_value also inserts new keys
print("after set_value:", config)

set_key(config, "name", "title")
print("after set_key:", config)

# Renaming to the same name is a no-op.
set_key(config, "title", "title")

# Renaming never overwrites, and the source must exist.
for label, action in {
    "rename onto existing key": lambda: set_key(config, "title", "version"),
    "rename missing key": lambda: set_key(config, "missing", "other"),
}.items():
    try:
        action()
    except KeyError as error:
        print(f"{label}: KeyError {error}")

print("unchanged by failures:", config)
