## @file python/src/Auctor/Scriptor/Fences/_convert.py
## @ingroup python_scriptor_fences
## @brief In-memory conversion between fence content formats.

"""In-memory conversion between fence content formats."""

import configparser
import datetime
import json
import re
from collections.abc import Mapping
from typing import Any

from Auctor.Scriptor import XML, YAML, FormatDetection, FormatDetectionError, UnsupportedOperationError

from ._model import CODE_FORMATS, DATA_FORMATS, Fence, FenceFormat, _split_lines, detect_fence_format, find_fences

_DEFAULT_SECTION = "DEFAULT"
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_ENV_ASSIGNMENT = re.compile(r"(?:export[ \t]+)?(?P<key>[A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(?P<value>.*)")
_ENV_COMMENT = re.compile(r"(?P<value>.*?)[ \t]+[#;].*")
_ENV_QUOTED = re.compile(r"(?P<quote>[\"'])(?P<value>.*?)(?P=quote)(?:[ \t]+[#;].*)?")
_ENV_PLAIN = re.compile(r"[A-Za-z0-9_./:@%+,-]*")
_MARKER = re.compile(r"(?P<type>int|float|bool|null|json|str):(?P<body>.*)", re.DOTALL)


def _format(value: FenceFormat | str) -> FenceFormat:
    return FenceFormat(value.lower() if isinstance(value, str) else value)


def _encode(value: Any) -> str:
    """Render a value as a string, marking its type unless it is a plain string."""
    if value is None:
        return "null:"
    if isinstance(value, bool):
        return "bool:true" if value else "bool:false"
    if isinstance(value, int):
        return f"int:{value}"
    if isinstance(value, float):
        return f"float:{value!r}"
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, str):
        if "\n" in value or "\r" in value:
            return "json:" + json.dumps(value, ensure_ascii=False)
        return f"str:{value}" if _MARKER.fullmatch(value) else value
    try:
        text = json.dumps(value, separators=(",", ":"), ensure_ascii=False, default=_json_default)
    except (TypeError, ValueError) as error:
        raise UnsupportedOperationError(f"value cannot be represented as typed text: {error}") from error
    # An escaped apostrophe keeps the text quotable in ENV; it only occurs inside JSON strings.
    return "json:" + text.replace("'", "\\u0027")


def _decode(text: str | None) -> Any:
    if text is None:
        return None
    match = _MARKER.fullmatch(text)
    if not match:
        return text
    kind, body = match["type"], match["body"]
    if kind == "int":
        return int(body)
    if kind == "float":
        return float(body)
    if kind == "bool":
        if body not in ("true", "false"):
            raise ValueError(f"invalid bool marker: {text!r}")
        return body == "true"
    if kind == "null":
        return None
    if kind == "json":
        return json.loads(body)
    return body


def _scalar(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, (str, int, float)):
        return str(value)
    raise UnsupportedOperationError(f"value is not a scalar: {type(value).__name__}")


def _parse_ini(content: str, typed: bool) -> dict[str, Any]:
    parser = configparser.ConfigParser(interpolation=None, allow_no_value=True, default_section="")
    parser.optionxform = str  # type: ignore[assignment,method-assign]
    parser.read_string(content)
    sections = {
        name: {key: _decode(value) if typed else value for key, value in parser.items(name)}
        for name in parser.sections()
    }
    if typed and _DEFAULT_SECTION in sections:
        # Typed output writes top-level scalars to DEFAULT; fold them back.
        loose = sections.pop(_DEFAULT_SECTION)
        return {**loose, **sections}
    return sections


def _parse_env(content: str, typed: bool) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for line in _split_lines(content):
        stripped = line.strip()
        if not stripped or stripped[0] in "#;":
            continue
        match = _ENV_ASSIGNMENT.fullmatch(stripped)
        if not match:
            raise ValueError(f"invalid ENV line: {line!r}")
        value = match["value"]
        quoted = _ENV_QUOTED.fullmatch(value)
        if quoted:
            value = quoted["value"]
        else:
            comment = _ENV_COMMENT.fullmatch(value)
            value = (comment["value"] if comment else value).rstrip()
        result[match["key"]] = _decode(value) if typed else value
    return result


def _parse(content: str, source: FenceFormat, typed: bool) -> Any:
    if source is FenceFormat.JSON:
        return json.loads(content)
    if source is FenceFormat.JSON_LINES:
        return [json.loads(line) for line in _split_lines(content) if line.strip()]
    if source is FenceFormat.YAML:
        return YAML.parse_yaml(content)
    if source is FenceFormat.XML:
        return XML.parse_xml(content, decode=_decode if typed else None)
    if source is FenceFormat.INI:
        return _parse_ini(content, typed)
    return _parse_env(content, typed)


def _flatten(data: Any, typed: bool) -> dict[str, str]:
    if not isinstance(data, Mapping):
        raise UnsupportedOperationError("ENV output requires a mapping")
    result: dict[str, str] = {}

    def walk(prefix: str, mapping: Mapping[str, Any]) -> None:
        for key, value in mapping.items():
            name = f"{prefix}__{key}" if prefix else str(key)
            if typed:
                value = _encode(value)
            elif isinstance(value, Mapping):
                walk(name, value)
                continue
            else:
                value = _scalar(value)
            if name in result:
                raise UnsupportedOperationError(f"ENV name collision: {name!r}")
            result[name] = value

    walk("", data)
    for name in result:
        if not _ENV_NAME.fullmatch(name):
            raise UnsupportedOperationError(f"invalid ENV name: {name!r}")
    return result


def _sections(data: Any, typed: bool) -> dict[str, dict[str, str | None]]:
    if not isinstance(data, Mapping):
        raise UnsupportedOperationError("INI output requires a mapping")
    sections: dict[str, dict[str, str | None]] = {}
    loose: dict[str, str | None] = {}
    for key, value in data.items():
        if isinstance(value, Mapping):
            if not typed and any(isinstance(item, Mapping) for item in value.values()):
                raise UnsupportedOperationError("INI output supports at most two levels")
            if typed:
                sections[str(key)] = {str(inner): _encode(item) for inner, item in value.items()}
                continue
            sections[str(key)] = {
                str(inner): None if inner_value is None else _scalar(inner_value)
                for inner, inner_value in value.items()
            }
        else:
            loose[str(key)] = _encode(value) if typed else _scalar(value)
    if loose:
        if _DEFAULT_SECTION in sections:
            raise UnsupportedOperationError("top-level values collide with a DEFAULT section")
        sections = {_DEFAULT_SECTION: loose, **sections}
    return sections


def _check_ini_name(name: str, *, section: bool) -> str:
    forbidden = "]\r\n" if section else "=:\r\n"
    if not name or name != name.strip() or any(char in name for char in forbidden) or name.startswith(("#", ";", "[")):
        raise UnsupportedOperationError(f"invalid INI {'section' if section else 'key'} name: {name!r}")
    return name


def _render_ini(data: Any, typed: bool) -> str:
    blocks = []
    for name, options in _sections(data, typed).items():
        lines = [f"[{_check_ini_name(name, section=True)}]"]
        for key, value in options.items():
            _check_ini_name(key, section=False)
            if value is None:
                lines.append(key)
            else:
                lines.append(f"{key} = " + value.replace("\r\n", "\n").replace("\n", "\n\t"))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n" if blocks else ""


def _render_env(data: Any, typed: bool) -> str:
    lines = []
    for key, value in _flatten(data, typed).items():
        if _ENV_PLAIN.fullmatch(value):
            rendered = value
        elif "\n" not in value and "\r" not in value and "'" not in value:
            rendered = f"'{value}'"
        elif "\n" not in value and "\r" not in value and '"' not in value:
            rendered = f'"{value}"'
        else:
            raise UnsupportedOperationError(f"value for {key} cannot be quoted in ENV")
        lines.append(f"{key}={rendered}")
    return "\n".join(lines) + "\n" if lines else ""


def _json_default(value: Any) -> str:
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    raise UnsupportedOperationError(f"value is not JSON serializable: {type(value).__name__}")


def _json_text(value: Any, **options: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, default=_json_default, **options)
    except (TypeError, ValueError) as error:
        raise UnsupportedOperationError(f"value cannot be represented in JSON: {error}") from error


def _render(data: Any, target: FenceFormat, typed: bool) -> str:
    if target is FenceFormat.JSON:
        return _json_text(data, indent=2) + "\n"
    if target is FenceFormat.JSON_LINES:
        records = data if isinstance(data, list) else [data]
        return "".join(_json_text(record) + "\n" for record in records)
    if target is FenceFormat.YAML:
        return YAML.serialize_yaml(data)
    if target is FenceFormat.XML:
        return XML.serialize_xml(data, encode=_encode if typed else None)
    if target is FenceFormat.INI:
        return _render_ini(data, typed)
    return _render_env(data, typed)


## @ingroup python_scriptor_fences
def convert_content(
    content: str,
    target: FenceFormat | str,
    *,
    source: FenceFormat | str | None = None,
    typed: bool = False,
) -> str:
    """Return content converted to the target, detecting the source when omitted.

    Return the original content when the target is TEXT or the source and
    target are the same; these paths do not parse or validate the content.

    INI and ENV values are strings, so converting typed JSON data to them is
    lossy by default. Nested JSON is flattened with ``__`` for ENV and limited
    to two levels for INI; top-level scalars go in an INI ``DEFAULT`` section.
    XML text and attributes also use markers when ``typed=True``.

    With ``typed=True`` INI and ENV values carry a marker prefix (``int:``,
    ``float:``, ``bool:``, ``null:``, ``json:`` for lists, mappings and
    multiline strings, ``str:`` to escape plain strings that look like a
    marker) and markers are decoded when reading INI or ENV. Plain strings are
    written unmarked. Typed ENV keeps top-level keys only, with nested values
    as ``json:``; typed INI folds ``DEFAULT`` back into top-level keys.

    TEXT and the code formats (PYTHON, CPP, LUA) are carried verbatim: any
    format converts to TEXT, TEXT converts to any code format, and TEXT holding
    data converts to the other data formats. Code is never translated between
    languages or into data formats.

    Raise ``TypeError`` for non-string content, ``ValueError`` for an invalid
    format name or malformed JSON, JSON Lines, YAML, XML, ENV, or typed marker,
    and ``configparser.Error`` for malformed INI. Raise ``FormatDetectionError``
    when a needed source format cannot be detected, ``UnsupportedOperationError``
    for unsupported conversions or unrepresentable output, and ``ImportError``
    when YAML parsing or serialization requires unavailable PyYAML. No failure
    sentinel is returned; other underlying parser errors can also propagate.
    """
    if not isinstance(content, str):
        raise TypeError("content must be a string")
    target = _format(target)
    if target is FenceFormat.TEXT:
        return content
    if source is None:
        source = detect_fence_format(content)
        if source is None:
            raise FormatDetectionError(FormatDetection())
    source = _format(source)
    if source is target:
        return content
    if source is FenceFormat.TEXT:
        if target in CODE_FORMATS:
            return content
        source = detect_fence_format(content)
        if source not in DATA_FORMATS:
            raise FormatDetectionError(FormatDetection())
    if source not in DATA_FORMATS or target not in DATA_FORMATS:
        raise UnsupportedOperationError(f"cannot convert {source.value} to {target.value}")
    return _render(_parse(content, source, typed), target, typed)


## @ingroup python_scriptor_fences
def convert_fence(
    fence: Fence,
    target: FenceFormat | str,
    *,
    source: FenceFormat | str | None = None,
    typed: bool = False,
) -> Fence:
    """Return a new fence with converted content and the target language tag.

    Raise ``FormatDetectionError`` when the source cannot be detected. Invalid
    formats, malformed content, unsupported conversions, and missing PyYAML
    raise the exceptions documented by ``convert_content``; no failure
    sentinel is returned.
    """
    target = _format(target)
    if source is None and target is not FenceFormat.TEXT:
        source = detect_fence_format(fence)
        if source is None:
            raise FormatDetectionError(FormatDetection())
    content = convert_content(fence.content, target, source=source, typed=typed)
    return fence.with_content(content, language=target.value)


## @ingroup python_scriptor_fences
def convert_fences(text: str, target: FenceFormat | str, *, typed: bool = False) -> str:
    """Return text with convertible fenced blocks converted to the target format.

    Unknown or already-target fences, code fences when the target is not TEXT,
    and text fences whose content cannot be detected as data are left unchanged.
    Text outside fences is preserved, including a missing final newline.

    Raise ``TypeError`` for non-string text and ``ValueError`` for an invalid
    target. Conversion errors documented by ``convert_content`` propagate,
    except that failed detection of data in a TEXT fence leaves it unchanged.
    No failure sentinel is returned.
    """
    target = _format(target)
    pieces = []
    position = 0
    for fence in find_fences(text):
        pieces.append(text[position : fence.start])
        original = text[fence.start : fence.end]
        current = detect_fence_format(fence)
        keep = current is None or current is target or (current in CODE_FORMATS and target is not FenceFormat.TEXT)
        if not keep:
            try:
                rendered = convert_fence(fence, target, source=current, typed=typed).render()
            except FormatDetectionError:
                if current is not FenceFormat.TEXT:
                    raise
                keep = True
        if keep:
            pieces.append(original)
        else:
            # render() always ends in a newline; keep the source's missing final newline.
            if not original.endswith(("\n", "\r")) and rendered.endswith(fence.newline):
                rendered = rendered[: -len(fence.newline)]
            pieces.append(rendered)
        position = fence.end
    pieces.append(text[position:])
    return "".join(pieces)
