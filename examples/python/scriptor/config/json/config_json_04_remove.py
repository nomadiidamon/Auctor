"""
@example config_json_04_remove.py
Remove entries while keeping every other entry and its formatting.
"""

from Auctor.Scriptor.Config.JSON import remove_entry

print(remove_entry('{ "first": 1, "second": 2, "third": 3 }', "second"))
print(remove_entry('{"first":1,"second":2}', "first"))
print(remove_entry('{"first":1,"second":2}', "second"))

multiline = '{\n  "a": 1,\n  "b": 2,\n  "c": 3\n}\n'
print(remove_entry(multiline, "b"), end="")

# Removing the only entry leaves a compact empty object.
print(remove_entry('{\n  "only": 1\n}', "only"))

# Braces and escapes inside strings do not confuse the scanner.
tricky = r'{"nested":{"list":[1,{"text":"},]\\\""}]},"keep":true}'
print(remove_entry(tricky, "nested"))
