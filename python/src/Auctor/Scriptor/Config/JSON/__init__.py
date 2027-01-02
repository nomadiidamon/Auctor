## @file python/src/Auctor/Scriptor/Config/JSON/__init__.py
## @ingroup python_scriptor_config
## @brief Targeted edits to top-level entries in standard JSON content.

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
    value = parse_json(content, strict=True)
    if not isinstance(value, dict):
        raise TypeError("JSON configuration content must contain an object")

    position = _skip_whitespace(content, 0) + 1
    members: list[tuple[str, int, int]] = []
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


## @ingroup python_scriptor_config
def get_value(content: str, key: str, default: object = None) -> object:
    """Return a top-level value, or ``default`` if the key is absent.

    For duplicate keys, return the last value. Raise ``TypeError`` for a
    non-string key or content, or a non-object document; ``json.JSONDecodeError``
    for malformed JSON; and ``ValueError`` for the ``NaN``, ``Infinity``, or
    ``-Infinity`` constants. A number such as ``1e400`` may parse as infinity.
    """
    _validate_key(key)
    if not isinstance(content, str):
        raise TypeError("JSON configuration content must be a string")
    value = parse_json(content, strict=True)
    if not isinstance(value, dict):
        raise TypeError("JSON configuration content must contain an object")
    return value.get(key, default)


## @ingroup python_scriptor_config
def set_value(content: str, key: str, value: object) -> str:
    """Return new content with an existing top-level value replaced.

    With duplicate keys the last occurrence is replaced. Raise ``KeyError`` if
    the key is absent; ``TypeError`` for a non-string key or content, a
    non-object document, or a value that cannot be serialized; and ``ValueError``
    for ``NaN``, ``Infinity``, or ``-Infinity`` constants in the input, a NaN or
    infinity value being serialized, or a circular value. A number such as
    ``1e400`` may parse as infinity. Malformed JSON raises ``json.JSONDecodeError``.
    """
    _validate_key(key)
    members, _ = _object_members(content)
    for member_key, value_start, value_end in reversed(members):
        if member_key == key:
            return content[:value_start] + serialize_json(value, strict=True) + content[value_end:]
    raise KeyError(key)


## @ingroup python_scriptor_config
def add_entry(content: str, key: str, value: object) -> str:
    """Return new content with a top-level entry appended, preserving layout.

    Raise ``KeyError`` if the key already exists; ``TypeError`` for a non-string
    key or content, a non-object document, or a value that cannot be serialized;
    and ``ValueError`` for ``NaN``, ``Infinity``, or ``-Infinity`` constants in
    the input, a NaN or infinity value being serialized, or a circular value. A
    number such as ``1e400`` may parse as infinity. Malformed JSON raises
    ``json.JSONDecodeError``.
    """
    _validate_key(key)
    members, closing = _object_members(content)
    if any(member_key == key for member_key, _, _ in members):
        raise KeyError(key)
    entry = f"{serialize_json(key)}: {serialize_json(value, strict=True)}"
    whitespace_start = closing
    while whitespace_start > 0 and content[whitespace_start - 1].isspace():
        whitespace_start -= 1

    # Layout comes from the object's own braces, not newlines outside them.
    opening = _skip_whitespace(content, 0)
    newline = "\r\n" if "\r\n" in content else "\n"

    if not members:
        if "\n" in content[opening + 1 : closing]:
            return content[:whitespace_start] + newline + "  " + entry + content[whitespace_start:]
        return content[:whitespace_start] + entry + content[whitespace_start:]

    first_key_start = _skip_whitespace(content, opening + 1)
    if "\n" in content[opening + 1 : first_key_start]:
        line_start = content.rfind("\n", 0, first_key_start) + 1
        indent = content[line_start:first_key_start]
        return content[:whitespace_start] + "," + newline + indent + entry + content[whitespace_start:]
    return content[:whitespace_start] + ", " + entry + content[whitespace_start:]


def _remove_member(content: str, members: list[tuple[str, int, int]], closing: int, index: int) -> str:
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
    return content[: opening + 1] + content[closing:]


## @ingroup python_scriptor_config
def remove_entry(content: str, key: str) -> str:
    """Return new content with every occurrence of the top-level key removed.

    Raise ``KeyError`` if the key is absent; ``TypeError`` for a non-string key
    or content, or a non-object document; ``json.JSONDecodeError`` for malformed
    JSON; and ``ValueError`` for the ``NaN``, ``Infinity``, or ``-Infinity``
    constants. A number such as ``1e400`` may parse as infinity.
    """
    _validate_key(key)
    members, _ = _object_members(content)
    if all(member[0] != key for member in members):
        raise KeyError(key)
    while True:
        members, closing = _object_members(content)
        indexes = [index for index, member in enumerate(members) if member[0] == key]
        if not indexes:
            return content
        content = _remove_member(content, members, closing, indexes[-1])


__all__ = ["get_value", "set_value", "add_entry", "remove_entry"]
