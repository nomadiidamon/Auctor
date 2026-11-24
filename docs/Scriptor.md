# Scriptor

Scriptor interprets and transforms content in memory. It does not read or write
files; Carmen owns filesystem access and may delegate content parsing or
serialization to Scriptor.

## JSON

`Auctor.Scriptor.JSON` helps applications work with JSON data in memory. It can
read JSON text into Python values, inspect and edit objects, work with nested
objects and lists, apply a group of changes, and turn the result back into
JSON text. It does not read or write files; Carmen owns that responsibility.

```python
from Auctor.Scriptor.JSON import (
	get_key,
	get_pair,
	get_pointer,
	get_value,
	merge_patch,
	parse_json,
	serialize_json,
)

value = parse_json('{"name": "Auctor"}')
content = serialize_json(value, indent=2, sort_keys=True)
name = get_value(value, "name")
pair = get_pair(value, "name")
key = get_key({"name": "Auctor"}, "Auctor")
nested = get_pointer({"settings": {"enabled": True}}, "/settings/enabled")
```

`parse_json` turns JSON text into Python values such as dictionaries, lists,
strings, numbers, booleans, and `None`. `serialize_json` turns those values
back into JSON text. Optional formatting settings make output easier to read
or keep object keys in a consistent order.

The lookup helpers find a value by its key, return a key together with its
value, or find the first key that has a requested value. A caller may provide a
fallback for a missing lookup. This is useful for checking optional settings
without manually looping over an object.

The object-editing helpers can change a value, rename a key, add one or more
entries, or remove one or more entries. They edit the object in place. Adding
an entry that already exists is treated as an error rather than silently
replacing data. Batch edits check the requested keys before making changes, and
repeating a key in a removal request removes it only once.

### Nested edits and grouped changes

The pointer helpers navigate into nested objects and lists using a slash path,
for example `/settings/enabled` or `/items/0`. They can read, replace, add, or
remove a value at that location. Adding to a list inserts at the chosen
position; using `-` appends to the end. Missing locations and malformed paths
raise an error instead of being silently ignored. An empty path refers to the
whole value: replacing it returns the new value for the caller to keep, while
removing the whole value is not allowed.

`merge_patch(target, changes)` applies a group of changes and returns an updated
copy, leaving the original untouched. Nested objects can be changed without
replacing their siblings; a field set to `None` is removed, while lists are
replaced as a whole. This is convenient for applying partial configuration
updates.

### Strict input and JSON Lines

`strict=True` asks parsing and serialization to reject special numeric values
that some JSON tools accept but other applications may not. The default stays
more permissive for compatibility.

The JSON Lines helpers read or write a series of separate JSON values, one per
line. Blank input lines are ignored, and non-empty output ends with a newline.
This format is useful for logs and batches of independent records.

## Planned areas

`Config`, `Parsing`, and `Fences` are package namespaces for future in-memory
configuration, pattern recognition, and fenced-block utilities. They do not
currently expose implementations.