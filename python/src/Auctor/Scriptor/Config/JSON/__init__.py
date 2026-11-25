"""Targeted edits to top-level entries in standard JSON content."""

import json

from Auctor.Scriptor.JSON import parse_json, serialize_json


def _skip_whitespace(content: str, position: int) -> int:
	while position < len(content) and content[position].isspace():
		position += 1
	return position


def _scan_string(content: str, position: int) -> int:
	position += 1
	while position < len(content):
		if content[position] == "\\":
			position += 2
		elif content[position] == '"':
			return position + 1
		else:
			position += 1
	return position


def _scan_value(content: str, position: int) -> int:
	position = _skip_whitespace(content, position)
	if content[position] == '"':
		return _scan_string(content, position)
	if content[position] == "{":
		position = _skip_whitespace(content, position + 1)
		while content[position] != "}":
			position = _scan_string(content, position)
			position = _skip_whitespace(content, position)
			position = _skip_whitespace(content, position + 1)
			position = _scan_value(content, position)
			position = _skip_whitespace(content, position)
			if content[position] == ",":
				position = _skip_whitespace(content, position + 1)
		return position + 1
	if content[position] == "[":
		position = _skip_whitespace(content, position + 1)
		while content[position] != "]":
			position = _scan_value(content, position)
			position = _skip_whitespace(content, position)
			if content[position] == ",":
				position = _skip_whitespace(content, position + 1)
		return position + 1
	while position < len(content) and content[position] not in ",}]" and not content[position].isspace():
		position += 1
	return position


def _object_members(content: str) -> tuple[list[tuple[str, int, int]], int]:
	if not isinstance(content, str):
		raise TypeError("JSON configuration content must be a string")
	value = parse_json(content)
	if not isinstance(value, dict):
		raise TypeError("JSON configuration content must contain an object")

	position = _skip_whitespace(content, 0) + 1
	closing = len(content) - 1
	members = []
	while True:
		position = _skip_whitespace(content, position)
		if content[position] == "}":
			return members, position
		key_start = position
		key_end = _scan_string(content, key_start)
		key = json.loads(content[key_start:key_end])
		value_start = _skip_whitespace(content, _skip_whitespace(content, key_end) + 1)
		value_end = _scan_value(content, value_start)
		members.append((key, value_start, value_end))
		position = _skip_whitespace(content, value_end)
		if content[position] == "}":
			return members, position
		position += 1


def _validate_key(key: str) -> None:
	if not isinstance(key, str):
		raise TypeError("JSON configuration keys must be strings")


def get_value(content: str, key: str, default: object = None) -> object:
	"""Read a top-level value from JSON content, returning default if absent."""
	_validate_key(key)
	if not isinstance(content, str):
		raise TypeError("JSON configuration content must be a string")
	value = parse_json(content)
	if not isinstance(value, dict):
		raise TypeError("JSON configuration content must contain an object")
	return value.get(key, default)


def set_value(content: str, key: str, value: object) -> str:
	"""Replace an existing top-level value without rewriting other source text."""
	_validate_key(key)
	members, _ = _object_members(content)
	for member_key, value_start, value_end in members:
		if member_key == key:
			return content[:value_start] + serialize_json(value) + content[value_end:]
	raise KeyError(key)


def add_entry(content: str, key: str, value: object) -> str:
	"""Append a top-level entry, preserving the existing object layout."""
	_validate_key(key)
	members, closing = _object_members(content)
	if any(member_key == key for member_key, _, _ in members):
		raise KeyError(key)
	entry = f"{serialize_json(key)}: {serialize_json(value)}"
	whitespace_start = closing
	while whitespace_start > 0 and content[whitespace_start - 1].isspace():
		whitespace_start -= 1

	if not members:
		if "\n" in content:
			newline = "\r\n" if "\r\n" in content else "\n"
			return content[:whitespace_start] + newline + "  " + entry + content[whitespace_start:]
		return content[:whitespace_start] + entry + content[whitespace_start:]

	if "\n" in content:
		newline = "\r\n" if "\r\n" in content else "\n"
		first_key_start = _skip_whitespace(content, _skip_whitespace(content, 0) + 1)
		line_start = content.rfind(newline, 0, first_key_start) + len(newline)
		indent = content[line_start:first_key_start]
		return content[:whitespace_start] + "," + newline + indent + entry + content[whitespace_start:]
	return content[:whitespace_start] + ", " + entry + content[whitespace_start:]


def remove_entry(content: str, key: str) -> str:
	"""Remove a top-level entry while leaving other entries and text intact."""
	_validate_key(key)
	members, closing = _object_members(content)
	index = next((index for index, member in enumerate(members) if member[0] == key), None)
	if index is None:
		raise KeyError(key)

	key_start = _skip_whitespace(content, _skip_whitespace(content, 0) + 1)
	for _, _, value_end in members[:index]:
		key_start = _skip_whitespace(content, value_end)
		if content[key_start] == ",":
			key_start = _skip_whitespace(content, key_start + 1)
	_, _, value_end = members[index]
	if index + 1 < len(members):
		next_key_start = _skip_whitespace(content, value_end)
		next_key_start = _skip_whitespace(content, next_key_start + 1)
		return content[:key_start] + content[next_key_start:]
	if index > 0:
		previous_value_end = members[index - 1][2]
		return content[:previous_value_end] + content[value_end:]
	opening = _skip_whitespace(content, 0)
	return content[:opening + 1] + content[closing:]


__all__ = ["get_value", "set_value", "add_entry", "remove_entry"]