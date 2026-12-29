## @file python/src/Auctor/Scriptor/Config/ENV/__init__.py
## @ingroup python_scriptor_config
## @brief Targeted edits to simple ENV assignment content.

"""Targeted edits to simple ENV assignment content."""

import re


_ASSIGNMENT = re.compile(
	r"(?P<prefix>^[ \t]*(?:export[ \t]+)?)(?P<key>[A-Za-z_][A-Za-z0-9_]*)(?P<before>[ \t]*)=(?P<after>[ \t]*)(?P<value>[^\r\n]*?)(?P<newline>\r\n|\r|\n)?"
)
_TRAILING_COMMENT = re.compile(r"(?P<value>.*?)(?P<comment>[ \t]+[#;].*)$")
_COMMENT_TAIL = re.compile(r"[ \t]+[#;].*")
_QUOTES = "\"'"
_LINE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+")


def _validate(content: str, key: str) -> None:
	if not isinstance(content, str):
		raise TypeError("ENV content must be a string")
	if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
		raise ValueError("ENV keys must be valid assignment names")


def _validate_value(value: str) -> None:
	if not isinstance(value, str):
		raise TypeError("ENV values must be strings")
	if "\n" in value or "\r" in value:
		raise ValueError("ENV values cannot contain line breaks")


def _lines(content: str) -> list[tuple[int, int, re.Match[str]]]:
	matches = []
	position = 0
	for line in _LINE.findall(content):
		match = _ASSIGNMENT.fullmatch(line)
		if match:
			matches.append((position, position + len(line), match))
		position += len(line)
	return matches


def _raw_value(value: str) -> str:
	if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
		return value[1:-1]
	return value


def _split(raw: str) -> tuple[str, str]:
	"""Split a raw value into its payload (quotes kept) and trailing comment."""
	if raw and raw[0] in _QUOTES:
		close = raw.find(raw[0], 1)
		if close != -1:
			rest = raw[close + 1:]
			if not rest or _COMMENT_TAIL.fullmatch(rest):
				return raw[:close + 1], rest
	comment = _TRAILING_COMMENT.fullmatch(raw)
	if comment:
		payload = comment.group("value").rstrip()
		return payload, raw[len(payload):]
	return raw, ""


def _encode(value: str) -> str:
	"""Quote a new value only when writing it bare would not read back unchanged."""
	if not value or (value[0] not in " \t" and _raw_value(_split(value)[0]) == value):
		return value
	for quote in "'\"":
		if quote not in value:
			return f"{quote}{value}{quote}"
	raise ValueError("value cannot be written without altering it when read back")


## @ingroup python_scriptor_config
def get_value(content: str, key: str, default: str | None = None) -> str | None:
	"""Read an assignment value, removing only matching outer quote marks."""
	_validate(content, key)
	for _, _, match in _lines(content):
		if match.group("key") == key:
			return _raw_value(_split(match.group("value"))[0])
	return default


## @ingroup python_scriptor_config
def set_value(content: str, key: str, value: str) -> str:
	"""Replace an existing assignment value, retaining its line style."""
	_validate(content, key)
	_validate_value(value)
	for start, end, match in _lines(content):
		if match.group("key") != key:
			continue
		old_payload, old_comment = _split(match.group("value"))
		if len(old_payload) >= 2 and old_payload[0] == old_payload[-1] and old_payload[0] in _QUOTES:
			quote = old_payload[0]
			if quote in value:
				raise ValueError(f"value cannot be represented using existing {quote} quotes")
			encoded = f"{quote}{value}{quote}"
		else:
			encoded = _encode(value)
		updated_line = (
			match.group("prefix") + key + match.group("before") + "="
			+ match.group("after") + encoded + old_comment + (match.group("newline") or "")
		)
		return content[:start] + updated_line + content[end:]
	raise KeyError(key)


## @ingroup python_scriptor_config
def add_entry(content: str, key: str, value: str) -> str:
	"""Append a new assignment, inferring the document newline convention."""
	_validate(content, key)
	_validate_value(value)
	if any(match.group("key") == key for _, _, match in _lines(content)):
		raise KeyError(key)
	newline = "\r\n" if "\r\n" in content else "\r" if "\r" in content and "\n" not in content else "\n"
	separator = "" if not content or content.endswith(("\n", "\r")) else newline
	return content + separator + f"{key}={_encode(value)}" + newline


## @ingroup python_scriptor_config
def remove_entry(content: str, key: str) -> str:
	"""Remove an assignment line, preserving every other source line."""
	_validate(content, key)
	for start, end, match in _lines(content):
		if match.group("key") == key:
			return content[:start] + content[end:]
	raise KeyError(key)


__all__ = ["get_value", "set_value", "add_entry", "remove_entry"]