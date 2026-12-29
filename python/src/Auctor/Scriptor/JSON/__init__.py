## @file python/src/Auctor/Scriptor/JSON/__init__.py
## @ingroup python_scriptor_json
## @brief JSON parsing and serialization for in-memory values.

"""JSON parsing and serialization for in-memory values.

@todo Add JSON schema validation and schema creation utilities.
"""

from copy import deepcopy
import json
from collections.abc import Iterable, Mapping, MutableMapping
from typing import Any


def _reject_json_constant(constant: str) -> None:
	raise ValueError(f"invalid JSON constant: {constant}")


## @ingroup python_scriptor_json
def parse_json(content: str | bytes | bytearray, *, strict: bool = False) -> Any:
	"""Parse a JSON document; strict mode rejects NaN and infinity constants."""
	if strict:
		return json.loads(content, parse_constant=_reject_json_constant)
	return json.loads(content)


## @ingroup python_scriptor_json
def serialize_json(
	value: Any,
	*,
	indent: int | None = None,
	sort_keys: bool = False,
	strict: bool = False,
) -> str:
	"""Serialize a value; strict mode rejects NaN and infinity values."""
	return json.dumps(value, indent=indent, sort_keys=sort_keys, allow_nan=not strict)


## @ingroup python_scriptor_json
def parse_json_lines(content: str | bytes | bytearray, *, strict: bool = False) -> list[Any]:
	"""Parse non-empty JSON Lines records into a list."""
	# Only \n ends a record; splitlines would also break on U+2028 and similar inside strings.
	if isinstance(content, (bytes, bytearray)):
		lines: list[Any] = content.split(b"\n")
	else:
		lines = content.split("\n")
	return [parse_json(line, strict=strict) for line in lines if line.strip()]


## @ingroup python_scriptor_json
def serialize_json_lines(values: Iterable[Any], *, strict: bool = False) -> str:
	"""Serialize values as JSON Lines, with a final newline when non-empty."""
	lines = [serialize_json(value, strict=strict) for value in values]
	return "\n".join(lines) + ("\n" if lines else "")


## @ingroup python_scriptor_json
def get_pair(mapping: Mapping[Any, Any], key: Any) -> tuple[Any, Any] | None:
	"""Return the key/value pair for key, or None when key is absent."""
	if key not in mapping:
		return None
	return key, mapping[key]


## @ingroup python_scriptor_json
def get_value(mapping: Mapping[Any, Any], key: Any, default: Any = None) -> Any:
	"""Return the value for key, or default when key is absent."""
	return mapping.get(key, default)


## @ingroup python_scriptor_json
def get_key(mapping: Mapping[Any, Any], value: Any, default: Any = None) -> Any:
	"""Return the first key matching value, or default when none matches."""
	for key, candidate in mapping.items():
		if candidate == value:
			return key
	return default


## @ingroup python_scriptor_json
def set_value(mapping: MutableMapping[Any, Any], key: Any, value: Any) -> None:
	"""Set or replace the value associated with key in place."""
	mapping[key] = value


## @ingroup python_scriptor_json
def set_key(mapping: MutableMapping[Any, Any], key: Any, new_key: Any) -> None:
	"""Rename key in place, raising KeyError if key is absent or new_key exists."""
	if key not in mapping:
		raise KeyError(key)
	if key == new_key:
		return
	if new_key in mapping:
		raise KeyError(new_key)

	mapping[new_key] = mapping.pop(key)


## @ingroup python_scriptor_json
def add_entry(mapping: MutableMapping[Any, Any], key: Any, value: Any) -> None:
	"""Add a key/value pair, raising KeyError rather than replacing an entry."""
	if key in mapping:
		raise KeyError(key)
	mapping[key] = value


## @ingroup python_scriptor_json
def add_entries(mapping: MutableMapping[Any, Any], entries: Mapping[Any, Any]) -> None:
	"""Add multiple pairs in place; reject existing keys before modifying mapping."""
	duplicates = mapping.keys() & entries.keys()
	if duplicates:
		raise KeyError(next(iter(duplicates)))
	mapping.update(entries)


## @ingroup python_scriptor_json
def remove_entry(mapping: MutableMapping[Any, Any], key: Any) -> Any:
	"""Remove and return a value, raising KeyError if key is absent."""
	return mapping.pop(key)


## @ingroup python_scriptor_json
def remove_entries(mapping: MutableMapping[Any, Any], keys: Iterable[Any]) -> dict[Any, Any]:
	"""Remove distinct keys and return their values; validate all keys first."""
	keys_to_remove = list(dict.fromkeys(keys))
	missing = [key for key in keys_to_remove if key not in mapping]
	if missing:
		raise KeyError(missing[0])

	removed = {key: mapping.pop(key) for key in keys_to_remove}
	return removed


def _pointer_tokens(pointer: str) -> list[str]:
	if not isinstance(pointer, str):
		raise TypeError("JSON Pointer must be a string")
	if pointer == "":
		return []
	if not pointer.startswith("/"):
		raise ValueError("JSON Pointer must be empty or start with '/'")

	tokens = []
	for token in pointer[1:].split("/"):
		decoded = ""
		index = 0
		while index < len(token):
			if token[index] == "~":
				if index + 1 >= len(token) or token[index + 1] not in "01":
					raise ValueError(f"invalid JSON Pointer escape in token: {token}")
				decoded += "/" if token[index + 1] == "1" else "~"
				index += 2
			else:
				decoded += token[index]
				index += 1
		tokens.append(decoded)
	return tokens


def _array_index(token: str, length: int, *, allow_end: bool = False) -> int:
	if not token.isascii() or not token.isdigit() or (len(token) > 1 and token.startswith("0")):
		raise ValueError(f"invalid JSON Pointer array index: {token}")
	index = int(token)
	maximum = length if allow_end else length - 1
	if index > maximum:
		raise IndexError(f"JSON Pointer array index out of range: {token}")
	return index


def _pointer_get_child(value: Any, token: str) -> Any:
	if isinstance(value, Mapping):
		if token not in value:
			raise KeyError(token)
		return value[token]
	if isinstance(value, list):
		return value[_array_index(token, len(value))]
	raise TypeError(f"cannot traverse JSON Pointer through {type(value).__name__}")


def _pointer_parent(document: Any, tokens: list[str]) -> Any:
	parent = document
	for token in tokens[:-1]:
		parent = _pointer_get_child(parent, token)
	return parent


## @ingroup python_scriptor_json
def get_pointer(document: Any, pointer: str) -> Any:
	"""Return the value addressed by an RFC 6901 JSON Pointer."""
	value = document
	for token in _pointer_tokens(pointer):
		value = _pointer_get_child(value, token)
	return value


## @ingroup python_scriptor_json
def set_pointer(document: Any, pointer: str, value: Any) -> Any:
	"""Replace an existing value at pointer; root replacement returns value."""
	tokens = _pointer_tokens(pointer)
	if not tokens:
		return value
	parent = _pointer_parent(document, tokens)
	token = tokens[-1]
	if isinstance(parent, MutableMapping):
		if token not in parent:
			raise KeyError(token)
		parent[token] = value
	elif isinstance(parent, list):
		parent[_array_index(token, len(parent))] = value
	else:
		raise TypeError(f"cannot assign through {type(parent).__name__}")
	return document


## @ingroup python_scriptor_json
def add_pointer(document: Any, pointer: str, value: Any) -> Any:
	"""Add a value at pointer; root replacement returns value."""
	tokens = _pointer_tokens(pointer)
	if not tokens:
		return value
	parent = _pointer_parent(document, tokens)
	token = tokens[-1]
	if isinstance(parent, MutableMapping):
		parent[token] = value
	elif isinstance(parent, list):
		if token == "-":
			parent.append(value)
		else:
			parent.insert(_array_index(token, len(parent), allow_end=True), value)
	else:
		raise TypeError(f"cannot add through {type(parent).__name__}")
	return document


## @ingroup python_scriptor_json
def remove_pointer(document: Any, pointer: str) -> Any:
	"""Remove and return the value at pointer; the document root cannot be removed."""
	tokens = _pointer_tokens(pointer)
	if not tokens:
		raise ValueError("cannot remove the document root")
	parent = _pointer_parent(document, tokens)
	token = tokens[-1]
	if isinstance(parent, MutableMapping):
		if token not in parent:
			raise KeyError(token)
		return parent.pop(token)
	if isinstance(parent, list):
		return parent.pop(_array_index(token, len(parent)))
	raise TypeError(f"cannot remove through {type(parent).__name__}")


## @ingroup python_scriptor_json
def merge_patch(target: Any, patch: Any) -> Any:
	"""Return a new value with an RFC 7396 JSON Merge Patch applied."""
	if not isinstance(patch, Mapping):
		return deepcopy(patch)

	result = deepcopy(dict(target)) if isinstance(target, Mapping) else {}
	for key, value in patch.items():
		if not isinstance(key, str):
			raise TypeError("JSON object keys must be strings")
		if value is None:
			result.pop(key, None)
		else:
			result[key] = merge_patch(result.get(key), value)
	return result


__all__ = [
	"parse_json",
	"serialize_json",
	"parse_json_lines",
	"serialize_json_lines",
	"get_pair",
	"get_value",
	"get_key",
	"set_value",
	"set_key",
	"add_entry",
	"add_entries",
	"remove_entry",
	"remove_entries",
	"get_pointer",
	"set_pointer",
	"add_pointer",
	"remove_pointer",
	"merge_patch",
]
