"""
@example json_08_batch_edits.py
Batch add and remove check every key first, so a failure leaves the object untouched.
"""

from Auctor.Scriptor.JSON import add_entries, remove_entries

config = {"a": 1, "b": 2}

add_entries(config, {"c": 3, "d": 4})
print("after add_entries:", config)

try:
    add_entries(config, {"e": 5, "a": 0})
except KeyError as error:
    print("add with a duplicate: KeyError", error)
print("nothing was added:", config)

# Repeating a key in a removal request removes it once.
removed = remove_entries(config, ["c", "d", "c"])
print("removed:", removed)
print("after remove_entries:", config)

try:
    remove_entries(config, ["a", "missing"])
except KeyError as error:
    print("remove with a missing key: KeyError", error)
print("nothing was removed:", config)
