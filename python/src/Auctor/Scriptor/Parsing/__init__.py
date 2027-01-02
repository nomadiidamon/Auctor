## @file python/src/Auctor/Scriptor/Parsing/__init__.py
## @ingroup python_scriptor_parsing
## @brief Format detection and pattern recognition for in-memory content.

"""Format detection and pattern recognition for in-memory content."""

import configparser
import json
import re
from pathlib import Path

from Auctor.Scriptor import ContentFormat, FormatDetection

_ENV_ASSIGNMENT = re.compile(r"(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=")
_ENV_COMMENT = re.compile(r"^[ \t]*(?:#|;)")


def _reject_json_constant(constant: str) -> None:
    raise ValueError(f"invalid JSON constant: {constant}")


def _format_from_filename(filename: str) -> ContentFormat | None:
    name = Path(filename).name.lower()
    if name.endswith(".json"):
        return ContentFormat.JSON
    if name.endswith((".ini", ".cfg", ".conf")):
        return ContentFormat.INI
    if name == ".env" or name.startswith(".env.") or name.endswith(".env"):
        return ContentFormat.ENV
    return None


def _content_candidates(content: str) -> tuple[ContentFormat, ...]:
    if not content.strip():
        return ()

    try:
        json.loads(content, parse_constant=_reject_json_constant)
        return (ContentFormat.JSON,)
    except (json.JSONDecodeError, ValueError):
        pass

    lines = [line.strip() for line in content.splitlines() if line.strip()]
    data_lines = [line for line in lines if not _ENV_COMMENT.match(line)]
    if not data_lines:
        return ()

    try:
        parser = configparser.ConfigParser(interpolation=None, allow_no_value=True)
        parser.read_string(content)
        if parser.sections():
            return (ContentFormat.INI,)
    except configparser.Error:
        pass

    if all(_ENV_ASSIGNMENT.match(line) for line in data_lines):
        return (ContentFormat.INI, ContentFormat.ENV)
    return ()


## @ingroup python_scriptor_parsing
def detect_format(
    content: str | None = None,
    *,
    format_hint: ContentFormat | str | None = None,
    filename: str | None = None,
) -> FormatDetection:
    """Identify a content format from a hint, filename, or content.

    Hints take precedence over filenames, which take precedence over content
    inspection. Assignment-only INI and ENV content is reported as ambiguous.
    No filesystem operations are performed. Return a `FormatDetection` result.
    Raise `TypeError` if `content` or `filename` has the wrong type and
    `ValueError` if `format_hint` is unsupported. Content inspection raises
    `RecursionError` for JSON nested beyond Python's recursion limit.
    """
    if content is not None and not isinstance(content, str):
        raise TypeError("content must be a string or None")
    if filename is not None and not isinstance(filename, str):
        raise TypeError("filename must be a string or None")

    if format_hint is not None:
        try:
            format_value = ContentFormat(format_hint.lower() if isinstance(format_hint, str) else format_hint)
        except ValueError as error:
            raise ValueError(f"unsupported content format: {format_hint}") from error
        return FormatDetection(format=format_value)

    if filename is not None:
        filename_format = _format_from_filename(filename)
        if filename_format is not None:
            return FormatDetection(format=filename_format)

    if content is None:
        return FormatDetection()

    candidates = _content_candidates(content)
    if len(candidates) == 1:
        return FormatDetection(format=candidates[0])
    return FormatDetection(candidates=candidates)


__all__ = ["detect_format"]
