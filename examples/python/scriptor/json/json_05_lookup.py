"""
@example json_05_lookup.py
Read values from an object by key, as a key/value pair, or find a key by value.
"""

from Auctor.Scriptor.JSON import get_key, get_pair, get_value

settings = {"name": "Auctor", "retries": 3, "backup": None, "alias": "Auctor"}

print("get_value:", get_value(settings, "name"))
print("missing with fallback:", get_value(settings, "timeout", 30))
print("missing without fallback:", get_value(settings, "timeout"))

print("get_pair:", get_pair(settings, "retries"))
# A stored None is still a pair; only a missing key gives None.
print("pair for a None value:", get_pair(settings, "backup"))
print("pair for a missing key:", get_pair(settings, "timeout"))

# get_key returns the first key with the value, in insertion order.
print("get_key:", get_key(settings, "Auctor"))
print("get_key missing:", get_key(settings, "nobody", "<none>"))
