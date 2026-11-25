"""Targeted edits to sectioned INI content."""

import configparser
import re


_SECTION = re.compile(r"^[ \t]*\[([^]]+)\][ \t]*(?:[#;].*)?(?:\r?\n)?$")
_OPTION = re.compile(
	r"^(?P<indent>[ \t]*)(?P<key>[^#;=:\s][^=:]*?)(?P<before>[ \t]*)(?P<delimiter>[=:])(?P<after>[ \t]*)(?P<value>.*?)(?P<newline>\r?\n)?$"
)


def _parse(content: str) -> configparser.ConfigParser:
	if not isinstance(content, str):
		raise TypeError("INI content must be a string")
	parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
	parser.read_string(content)
	return parser


def _validate_names(section: str, key: str) -> None:
	if not isinstance(section, str) or not section:
		raise ValueError("INI section names must be non-empty strings")
	if not isinstance(key, str) or not key or key.lstrip().startswith(("#", ";")):
		raise ValueError("INI keys must be non-empty strings")


def get_value(content: str, section: str, key: str, default: str | None = None) -> str | None:
	"""Read an option value from an INI section."""
	_validate_names(section, key)
	parser = _parse(content)
	return parser.get(section, key, fallback=default)


def _section_ranges(content: str) -> list[tuple[str, int, int]]:
	ranges = []
	position = 0
	current_name = ""
	current_start = 0
	for line in content.splitlines(keepends=True):
		section_match = _SECTION.fullmatch(line)
		if section_match:
			if current_name:
				ranges.append((current_name, current_start, position))
			current_name = section_match.group(1).strip()
			current_start = position + len(line)
		position += len(line)
	if current_name:
		ranges.append((current_name, current_start, len(content)))
	return ranges


def _find_option(content: str, section: str, key: str) -> tuple[int, int, re.Match[str]] | None:
	for name, start, end in _section_ranges(content):
		if name != section:
			continue
		position = start
		for line in content[start:end].splitlines(keepends=True):
			match = _OPTION.fullmatch(line)
			if match and match.group("key").strip().casefold() == key.casefold():
				return position, position + len(line), match
			position += len(line)
	return None


def set_value(content: str, section: str, key: str, value: str) -> str:
	"""Replace an existing option value while retaining delimiter and comments."""
	_validate_names(section, key)
	if not isinstance(value, str):
		raise TypeError("INI values must be strings")
	_parse(content)
	found = _find_option(content, section, key)
	if found is None:
		raise KeyError((section, key))
	start, end, match = found
	old_value = match.group("value")
	comment_match = re.search(r"[ \t]+[#;].*$", old_value)
	comment = comment_match.group(0) if comment_match else ""
	if comment:
		value = value.rstrip()
	updated = (
		match.group("indent") + match.group("key") + match.group("before")
		+ match.group("delimiter") + match.group("after") + value + comment
		+ (match.group("newline") or "")
	)
	return content[:start] + updated + content[end:]


def add_entry(content: str, section: str, key: str, value: str) -> str:
	"""Add an option to an existing section or append a new section."""
	_validate_names(section, key)
	if not isinstance(value, str):
		raise TypeError("INI values must be strings")
	parser = _parse(content)
	if parser.has_option(section, key):
		raise KeyError((section, key))
	newline = "\r\n" if "\r\n" in content else "\n"
	section_ranges = _section_ranges(content)
	for name, _, end in section_ranges:
		if name == section:
			insertion = end
			while content[:insertion].endswith(newline * 2):
				insertion -= len(newline)
			separator = "" if insertion == 0 or content[:insertion].endswith(("\n", "\r")) else newline
			return content[:insertion] + separator + f"{key} = {value}" + newline + content[insertion:]
	separator = "" if not content or content.endswith(("\n", "\r")) else newline
	if content and not content.endswith(newline * 2):
		separator += newline
	return content + separator + f"[{section}]{newline}{key} = {value}{newline}"


def remove_entry(content: str, section: str, key: str) -> str:
	"""Remove an option line without changing unrelated sections or comments."""
	_validate_names(section, key)
	_parse(content)
	found = _find_option(content, section, key)
	if found is None:
		raise KeyError((section, key))
	start, end, _ = found
	return content[:start] + content[end:]


__all__ = ["get_value", "set_value", "add_entry", "remove_entry"]