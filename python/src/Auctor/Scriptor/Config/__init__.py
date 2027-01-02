## @file python/src/Auctor/Scriptor/Config/__init__.py
## @ingroup python_scriptor_config
## @brief Content-string configuration operations that never perform filesystem I/O.

"""Content-string configuration operations that never perform filesystem I/O."""

from types import ModuleType
from typing import Any

from Auctor.Scriptor import ContentFormat, FormatDetectionError
from Auctor.Scriptor.Parsing import detect_format

from . import ENV, INI, JSON


def _resolve_format(
    content: str,
    format_hint: ContentFormat | str | None,
    filename: str | None,
) -> ContentFormat:
    detection = detect_format(content, format_hint=format_hint, filename=filename)
    if detection.format is None:
        raise FormatDetectionError(detection)
    return detection.format


def _helper(format_value: ContentFormat) -> ModuleType:
    return {
        ContentFormat.JSON: JSON,
        ContentFormat.INI: INI,
        ContentFormat.ENV: ENV,
    }[format_value]


## @ingroup python_scriptor_config
def get_value(
    content: str,
    key: str,
    *,
    format_hint: ContentFormat | str | None = None,
    filename: str | None = None,
    section: str | None = None,
    default: Any = None,
) -> object:
    """Return the config value, or ``default`` when the entry is absent.

    Raise ``FormatDetectionError`` if the format is unknown or ambiguous,
    ``ValueError`` for an unsupported hint or a missing INI section. Invalid
    format-specific names or input types may raise ``ValueError`` or ``TypeError``.
    JSON decoding errors and ``configparser.Error`` parsing failures also propagate.
    """
    format_value = _resolve_format(content, format_hint, filename)
    if format_value is ContentFormat.INI:
        if section is None:
            raise ValueError("INI operations require a section")
        return INI.get_value(content, section, key, default)
    if format_value is ContentFormat.JSON:
        return JSON.get_value(content, key, default)
    return ENV.get_value(content, key, default)


## @ingroup python_scriptor_config
def set_value(
    content: str,
    key: str,
    value: Any,
    *,
    format_hint: ContentFormat | str | None = None,
    filename: str | None = None,
    section: str | None = None,
) -> str:
    """Return new content with an existing config value updated.

    Raise ``KeyError`` if the entry is absent, ``FormatDetectionError`` if the
    format is unknown or ambiguous, and ``ValueError`` for an unsupported hint,
    a missing INI section, or an unrepresentable value. Invalid format-specific
    names or input types may raise ``ValueError`` or ``TypeError``; JSON
    decoding/serialization errors and ``configparser.Error`` parsing failures also
    propagate.
    """
    format_value = _resolve_format(content, format_hint, filename)
    if format_value is ContentFormat.INI:
        if section is None:
            raise ValueError("INI operations require a section")
        return INI.set_value(content, section, key, value)
    return _helper(format_value).set_value(content, key, value)


## @ingroup python_scriptor_config
def add_entry(
    content: str,
    key: str,
    value: Any,
    *,
    format_hint: ContentFormat | str | None = None,
    filename: str | None = None,
    section: str | None = None,
) -> str:
    """Return new content with an entry added; INI may add a new section.

    Raise ``KeyError`` if the entry already exists, ``FormatDetectionError`` if
    the format is unknown or ambiguous, and ``ValueError`` for an unsupported
    hint, a missing INI section, or an unrepresentable value. Invalid
    format-specific names or input types may raise ``ValueError`` or ``TypeError``;
    JSON decoding/serialization errors and ``configparser.Error`` parsing failures
    also propagate.
    """
    format_value = _resolve_format(content, format_hint, filename)
    if format_value is ContentFormat.INI:
        if section is None:
            raise ValueError("INI operations require a section")
        return INI.add_entry(content, section, key, value)
    return _helper(format_value).add_entry(content, key, value)


## @ingroup python_scriptor_config
def remove_entry(
    content: str,
    key: str,
    *,
    format_hint: ContentFormat | str | None = None,
    filename: str | None = None,
    section: str | None = None,
) -> str:
    """Return new content with an existing config entry removed.

    Raise ``KeyError`` if the entry is absent, ``FormatDetectionError`` if the
    format is unknown or ambiguous, and ``ValueError`` for an unsupported hint,
    or a missing INI section. Invalid format-specific names or input types may
    raise ``ValueError`` or ``TypeError``; JSON decoding errors and
    ``configparser.Error`` parsing failures also propagate.
    """
    format_value = _resolve_format(content, format_hint, filename)
    if format_value is ContentFormat.INI:
        if section is None:
            raise ValueError("INI operations require a section")
        return INI.remove_entry(content, section, key)
    return _helper(format_value).remove_entry(content, key)


__all__ = ["get_value", "set_value", "add_entry", "remove_entry", "JSON", "INI", "ENV"]
