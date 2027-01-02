## @file python/src/Auctor/Scriptor/XML/__init__.py
## @ingroup python_scriptor_xml
## @brief XML parsing and serialization for in-memory values.

"""XML parsing and serialization for in-memory values.

Mapping convention: an element becomes a mapping keyed by child tag, attributes
use an ``@`` prefix, mixed text uses ``#text``, repeated children become lists,
and an element with only text is its text (``None`` when empty).
"""

import datetime
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from typing import Any

from Auctor.Scriptor import UnsupportedOperationError

## @brief XML language tags recognized by Scriptor.
## @ingroup python_scriptor_xml
TAGS = frozenset({"xml"})

_DECLARATIONS = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)", re.IGNORECASE)
_NAME = re.compile(r"[A-Za-z_][\w.\-]*")
_TEXT_KEY = "#text"
_INVALID_CHARS = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def _check_name(name: str) -> str:
    if not _NAME.fullmatch(name):
        raise UnsupportedOperationError(f"invalid XML name: {name!r}")
    return name


def _plain_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, (str, int, float)):
        return str(value)
    raise UnsupportedOperationError(f"value is not a scalar: {type(value).__name__}")


def _element_value(element: ET.Element, decode: Callable[[str], Any] | None) -> Any:
    convert = decode or (lambda text: text)
    text = "".join(part for part in (element.text, *(child.tail for child in element)) if part).strip()
    result: dict[str, Any] = {f"@{key}": convert(value) for key, value in element.attrib.items()}

    grouped: dict[str, list[Any]] = {}
    for child in element:
        grouped.setdefault(child.tag, []).append(_element_value(child, decode))

    if not result and not grouped:
        if text:
            return convert(text)
        return decode("") if decode else None

    if text:
        result[_TEXT_KEY] = convert(text)
    for tag, values in grouped.items():
        result[tag] = values[0] if len(values) == 1 else values
    return result


## @ingroup python_scriptor_xml
def parse_xml(content: str, *, decode: Callable[[str], Any] | None = None) -> dict[str, Any]:
    """Parse an XML document into ``{root_tag: value}``.

    DOCTYPE and ENTITY declarations are rejected. ``decode`` converts each text
    and attribute string; the default keeps strings and maps empty leaf elements
    without attributes to ``None``. With ``decode``, those leaves are passed to it
    as ``""``.

    Raise ``ValueError`` for rejected declarations or malformed XML, wrapping
    ``xml.etree.ElementTree.ParseError`` for malformed XML. Invalid input types
    and exceptions from ``decode`` propagate, as does ``RecursionError`` for
    very deeply nested documents; no failure sentinel is returned.
    """
    if _DECLARATIONS.search(content):
        raise ValueError("XML DOCTYPE and ENTITY declarations are not supported")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise ValueError(f"invalid XML: {error}") from error
    return {root.tag: _element_value(root, decode)}


def _fill(element: ET.Element, value: Any, encode: Callable[[Any], str] | None) -> None:
    convert = encode or _plain_text

    def text_of(item: Any) -> str | None:
        text = convert(item)
        if text is not None and _INVALID_CHARS.search(text):
            raise UnsupportedOperationError("text contains characters that XML cannot represent")
        return text

    if isinstance(value, Mapping):
        for key, item in value.items():
            key = str(key)
            if key == _TEXT_KEY:
                element.text = text_of(item)
            elif key.startswith("@"):
                element.set(_check_name(key[1:]), text_of(item) or "")
            else:
                for entry in item if isinstance(item, list) else [item]:
                    if isinstance(entry, list):
                        raise UnsupportedOperationError("XML output does not support nested lists")
                    element.append(_build(key, entry, encode))
    elif isinstance(value, list):
        for entry in value:
            element.append(_build("item", entry, encode))
    else:
        element.text = text_of(value)


def _build(tag: str, value: Any, encode: Callable[[Any], str] | None) -> ET.Element:
    element = ET.Element(_check_name(tag))
    _fill(element, value, encode)
    return element


## @ingroup python_scriptor_xml
def serialize_xml(data: Any, *, encode: Callable[[Any], str] | None = None) -> str:
    """Serialize a value as indented XML.

    A mapping with one non-list entry supplies the root element; any other value
    is wrapped in ``<root>`` (lists become ``<item>`` children). ``encode``
    converts scalars to text; the default writes ``true``/``false`` and leaves
    ``None`` as an empty element. Return the XML string with a trailing newline.

    Raise ``UnsupportedOperationError`` for element or attribute names that do
    not match ``[A-Za-z_][\\w.\\-]*``, unsupported scalar values, nested lists as
    mapping children, or characters XML cannot represent. This name check is not
    complete XML name validation and may allow invalid XML names.
    Exceptions from ``encode`` and invalid callback results propagate, as does
    ``RecursionError`` for very deeply nested values; no failure sentinel is
    returned.
    """
    if isinstance(data, Mapping) and len(data) == 1:
        ((tag, value),) = data.items()
        tag = str(tag)
        if not isinstance(value, list) and tag != _TEXT_KEY and not tag.startswith("@"):
            root = _build(tag, value, encode)
        else:
            root = _build("root", data, encode)
    else:
        root = _build("root", data, encode)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode") + "\n"


## @ingroup python_scriptor_xml
def looks_like(content: str) -> bool:
    """Return whether content is accepted as XML, or False for invalid XML.

    DOCTYPE and ENTITY declarations are rejected even if otherwise well-formed.
    Invalid input types can raise instead of returning False.
    """
    if not content.lstrip().startswith("<"):
        return False
    try:
        parse_xml(content)
    except ValueError:
        return False
    return True


__all__ = ["TAGS", "looks_like", "parse_xml", "serialize_xml"]
