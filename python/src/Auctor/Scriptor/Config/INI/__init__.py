## @file python/src/Auctor/Scriptor/Config/INI/__init__.py
## @ingroup python_scriptor_config
## @brief Targeted edits to sectioned INI content.

"""Targeted edits to sectioned INI content."""

import configparser
import re

_SECTION = re.compile(r"^[ \t]*\[([^]]+)\][ \t]*(?:[#;][^\r\n]*)?(?:\r\n|\r|\n)?$")
_OPTION = re.compile(
    r"^(?P<indent>[ \t]*)(?P<key>[^#;=:\s][^=:]*?)(?P<before>[ \t]*)(?P<delimiter>[=:])"
    r"(?P<after>[ \t]*)(?P<value>[^\r\n]*?)(?P<newline>\r\n|\r|\n)?$"
)
_LINE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+")
_UNREADABLE_VALUE = re.compile(r"^[#;]|\s[#;]")


def _parse(content: str) -> configparser.ConfigParser:
    if not isinstance(content, str):
        raise TypeError("INI content must be a string")
    parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
    # configparser only splits lines on \n, so a lone \r would hide every option.
    parser.read_string(content.replace("\r\n", "\n").replace("\r", "\n"))
    return parser


def _validate_names(section: str, key: str) -> None:
    if not isinstance(section, str) or not section or any(char in section for char in "]\r\n"):
        raise ValueError("INI section names must be non-empty strings without ']' or line breaks")
    if (
        not isinstance(key, str)
        or not key
        or key != key.strip()
        or key.startswith(("#", ";", "["))
        or any(char in key for char in "=:\r\n")
    ):
        raise ValueError("INI keys must be non-empty, trimmed strings without '=', ':' or line breaks")


def _validate_value(value: str) -> None:
    if not isinstance(value, str):
        raise TypeError("INI values must be strings")
    if "\n" in value or "\r" in value:
        raise ValueError("INI values cannot contain line breaks")
    if value != value.strip() or _UNREADABLE_VALUE.search(value):
        raise ValueError("INI values cannot have surrounding whitespace or contain a comment marker")


## @ingroup python_scriptor_config
def get_value(content: str, section: str, key: str, default: str | None = None) -> str | None:
    """Return an option value, or ``default`` if the section or option is absent.

    The parser's default-section values are considered. Raise ``ValueError`` for
    an invalid section or key, ``TypeError`` for non-string content, and
    ``configparser.Error`` if the content cannot be parsed.
    """
    _validate_names(section, key)
    parser = _parse(content)
    return parser.get(section, key, fallback=default)


def _section_ranges(content: str) -> list[tuple[str, int, int]]:
    ranges = []
    position = 0
    current_name = ""
    current_start = 0
    for line in _LINE.findall(content):
        section_match = _SECTION.fullmatch(line)
        if section_match:
            if current_name:
                ranges.append((current_name, current_start, position))
            current_name = section_match.group(1)
            current_start = position + len(line)
        position += len(line)
    if current_name:
        ranges.append((current_name, current_start, len(content)))
    return ranges


def _continuation_end(lines: list[str], index: int, indent: int) -> int:
    """Return the index of the last line of the option's value, including indented continuations."""
    last = index
    for position in range(index + 1, len(lines)):
        text = lines[position].strip()
        if not text or text[0] in "#;":
            continue
        if len(lines[position]) - len(lines[position].lstrip(" \t")) <= indent:
            break
        last = position
    return last


def _find_option(content: str, section: str, key: str) -> tuple[int, int, re.Match[str]] | None:
    """Locate an option; the span covers its continuation lines, the match is its first line."""
    for name, start, end in _section_ranges(content):
        if name != section:
            continue
        lines = _LINE.findall(content[start:end])
        index = 0
        position = start
        while index < len(lines):
            match = _OPTION.fullmatch(lines[index])
            if not match:
                position += len(lines[index])
                index += 1
                continue
            last = _continuation_end(lines, index, len(match.group("indent")))
            span = sum(len(line) for line in lines[index : last + 1])
            if match.group("key").strip().casefold() == key.casefold():
                return position, position + span, match
            position += span
            index = last + 1
    return None


## @ingroup python_scriptor_config
def set_value(content: str, section: str, key: str, value: str) -> str:
    """Return new content with an existing option value replaced.

    The delimiter and inline comment are retained. Raise ``KeyError`` if the
    option is not found in the named section, ``ValueError`` for invalid names
    or an unrepresentable value, ``TypeError`` for non-string content or value,
    and ``configparser.Error`` if the content cannot be parsed.
    """
    _validate_names(section, key)
    _validate_value(value)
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
        match.group("indent")
        + match.group("key")
        + match.group("before")
        + match.group("delimiter")
        + match.group("after")
        + value
        + comment
        + (match.group("newline") or "")
    )
    return content[:start] + updated + content[end:]


## @ingroup python_scriptor_config
def add_entry(content: str, section: str, key: str, value: str) -> str:
    """Return new content with an option added, appending a section if needed.

    Raise ``KeyError`` if the parser finds the option in the section, including
    through defaults; ``ValueError`` for invalid names or an unrepresentable
    value; ``TypeError`` for non-string content or value; and
    ``configparser.Error`` if the content cannot be parsed.
    """
    _validate_names(section, key)
    _validate_value(value)
    parser = _parse(content)
    if parser.has_option(section, key):
        raise KeyError((section, key))
    newline = "\r\n" if "\r\n" in content else "\r" if "\r" in content and "\n" not in content else "\n"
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


## @ingroup python_scriptor_config
def remove_entry(content: str, section: str, key: str) -> str:
    """Return new content with an option and its continuation lines removed.

    Raise ``KeyError`` if the option is not found in the named section,
    ``ValueError`` for invalid names, ``TypeError`` for non-string content, and
    ``configparser.Error`` if the content cannot be parsed.
    """
    _validate_names(section, key)
    _parse(content)
    found = _find_option(content, section, key)
    if found is None:
        raise KeyError((section, key))
    start, end, _ = found
    return content[:start] + content[end:]


__all__ = ["get_value", "set_value", "add_entry", "remove_entry"]
