## @file python/src/Auctor/Scriptor/Fences/_model.py
## @ingroup python_scriptor_fences
## @brief Fenced block model, discovery, and format detection.

"""Fenced block model, discovery, and format detection."""

import json
import re
from dataclasses import dataclass, replace
from enum import Enum

from Auctor.Scriptor import CPP, XML, YAML, ContentFormat, Lua, Python
from Auctor.Scriptor.Parsing import detect_format


## @class FenceFormat
## @ingroup python_scriptor_fences
class FenceFormat(str, Enum):
    """Content formats recognized inside a fenced block."""

    ## @brief JSON data format.
    ## @var JSON
    ## @ingroup python_scriptor_fences
    JSON = "json"
    ## @brief JSON Lines data format.
    ## @var JSON_LINES
    ## @ingroup python_scriptor_fences
    JSON_LINES = "jsonl"
    ## @brief INI data format.
    ## @var INI
    ## @ingroup python_scriptor_fences
    INI = "ini"
    ## @brief ENV assignment data format.
    ## @var ENV
    ## @ingroup python_scriptor_fences
    ENV = "env"
    ## @brief YAML data format.
    ## @var YAML
    ## @ingroup python_scriptor_fences
    YAML = "yaml"
    ## @brief XML data format.
    ## @var XML
    ## @ingroup python_scriptor_fences
    XML = "xml"
    ## @brief Plain-text data format.
    ## @var TEXT
    ## @ingroup python_scriptor_fences
    TEXT = "text"
    ## @brief Python code format; recognized but not translated.
    ## @var PYTHON
    ## @ingroup python_scriptor_fences
    PYTHON = "python"
    ## @brief C++ code format; recognized but not translated.
    ## @var CPP
    ## @ingroup python_scriptor_fences
    CPP = "cpp"
    ## @brief Lua code format; recognized but not translated.
    ## @var LUA
    ## @ingroup python_scriptor_fences
    LUA = "lua"


## @brief Data formats supported for fenced-block conversion.
## @ingroup python_scriptor_fences
DATA_FORMATS = frozenset(
    {
        FenceFormat.JSON,
        FenceFormat.JSON_LINES,
        FenceFormat.INI,
        FenceFormat.ENV,
        FenceFormat.YAML,
        FenceFormat.XML,
    }
)
## @brief Programming-language formats recognized but not translated.
## @ingroup python_scriptor_fences
CODE_FORMATS = frozenset({FenceFormat.PYTHON, FenceFormat.CPP, FenceFormat.LUA})

_LANGUAGE_TAGS = {
    "json": FenceFormat.JSON,
    "jsonl": FenceFormat.JSON_LINES,
    "ndjson": FenceFormat.JSON_LINES,
    "ini": FenceFormat.INI,
    "cfg": FenceFormat.INI,
    "env": FenceFormat.ENV,
    "dotenv": FenceFormat.ENV,
    **dict.fromkeys(YAML.TAGS, FenceFormat.YAML),
    **dict.fromkeys(XML.TAGS, FenceFormat.XML),
    "text": FenceFormat.TEXT,
    "txt": FenceFormat.TEXT,
    "plain": FenceFormat.TEXT,
    "plaintext": FenceFormat.TEXT,
    **dict.fromkeys(Python.TAGS, FenceFormat.PYTHON),
    **dict.fromkeys(CPP.TAGS, FenceFormat.CPP),
    **dict.fromkeys(Lua.TAGS, FenceFormat.LUA),
}

_OPENING = re.compile(r"(?P<indent> {0,3})(?P<marker>`{3,}|~{3,})[ \t]*(?P<info>.*?)[ \t]*")
# Markdown ends lines only at CR, LF, or CRLF; str.splitlines also splits on form feeds and Unicode separators.
_LINE = re.compile(r"[^\r\n]*(?:\r\n|\n|\r)|[^\r\n]+")
_LINE_BREAK = re.compile(r"\r\n|\n|\r")


def _split_lines(text: str) -> list[str]:
    lines = _LINE_BREAK.split(text)
    if lines and lines[-1] == "":
        lines.pop()
    return lines


## @class Fence
## @ingroup python_scriptor_fences
@dataclass(frozen=True)
class Fence:
    """A fenced block located in a document.

    ``content`` is the body with the fence indentation removed. ``start`` and
    ``end`` are offsets of the whole block in the source text; ``end`` includes
    the closing line's newline when present.
    """

    ## @brief Character used to open and close the fence.
    ## @ingroup python_scriptor_fences
    marker: str
    ## @brief Number of repeated marker characters.
    ## @ingroup python_scriptor_fences
    length: int
    ## @brief Fence info string following the opening marker.
    ## @ingroup python_scriptor_fences
    info: str
    ## @brief Fence body with opening indentation removed.
    ## @var content
    ## @ingroup python_scriptor_fences
    content: str
    ## @brief Number of leading spaces before the opening marker.
    ## @var indent
    ## @ingroup python_scriptor_fences
    indent: int = 0
    ## @brief Whether a matching closing marker was found.
    ## @var closed
    ## @ingroup python_scriptor_fences
    closed: bool = True
    ## @brief Newline sequence used by the source fence.
    ## @var newline
    ## @ingroup python_scriptor_fences
    newline: str = "\n"
    ## @brief Start offset of the complete fence in the source text.
    ## @var start
    ## @ingroup python_scriptor_fences
    start: int = 0
    ## @brief End offset of the complete fence in the source text.
    ## @var end
    ## @ingroup python_scriptor_fences
    end: int = 0

    ## @ingroup python_scriptor_fences
    @property
    def language(self) -> str:
        """Return the first word of the fence info string, or an empty string."""
        return self.info.split(None, 1)[0] if self.info.strip() else ""

    ## @ingroup python_scriptor_fences
    def with_content(self, content: str, *, language: str | None = None) -> "Fence":
        """Return a copy with new content and, optionally, a new language tag."""
        info = self.info
        if language is not None:
            rest = info.split(None, 1)[1] if len(info.split(None, 1)) > 1 else ""
            info = f"{language} {rest}".strip()
        longest = max((len(run) for run in re.findall(re.escape(self.marker) + "+", content)), default=0)
        return replace(self, content=content, info=info, length=max(self.length, longest + 1))

    ## @ingroup python_scriptor_fences
    def render(self) -> str:
        """Return the fence as text, using the original newline style."""
        pad = " " * self.indent
        lines = [f"{pad}{self.marker * self.length}{self.info}"]
        lines.extend(f"{pad}{line}" if line else line for line in _split_lines(self.content))
        if self.closed:
            lines.append(f"{pad}{self.marker * self.length}")
        return self.newline.join(lines) + self.newline


## @ingroup python_scriptor_fences
def find_fences(text: str) -> list[Fence]:
    """Return backtick and tilde fenced blocks found in text.

    An unclosed opening fence is returned as a block that runs to the end.
    Raise `TypeError` if `text` is not a string.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    fences: list[Fence] = []
    lines = _LINE.findall(text)
    offsets = []
    position = 0
    for line in lines:
        offsets.append(position)
        position += len(line)

    index = 0
    while index < len(lines):
        stripped = lines[index].rstrip("\r\n")
        match = _OPENING.fullmatch(stripped)
        if not match or (match["marker"][0] == "`" and "`" in match["info"]):
            index += 1
            continue

        marker = match["marker"]
        indent = len(match["indent"])
        closing = re.compile(rf" {{0,3}}{re.escape(marker[0])}{{{len(marker)},}}[ \t]*")
        body: list[str] = []
        closed = False
        cursor = index + 1
        while cursor < len(lines):
            if closing.fullmatch(lines[cursor].rstrip("\r\n")):
                closed = True
                break
            body.append(lines[cursor])
            cursor += 1

        end_index = cursor if closed else len(lines) - 1
        newline = "\r\n" if lines[index].endswith("\r\n") else "\n"
        content_lines = []
        for line in body:
            trim = len(line) - len(line.lstrip(" "))
            content_lines.append(line[min(trim, indent) :].rstrip("\r\n"))
        content = newline.join(content_lines) + (newline if content_lines else "")

        fences.append(
            Fence(
                marker=marker[0],
                length=len(marker),
                info=match["info"],
                content=content,
                indent=indent,
                closed=closed,
                newline=newline,
                start=offsets[index],
                end=offsets[end_index] + len(lines[end_index]),
            )
        )
        index = end_index + 1
    return fences


def _is_json_container(content: str) -> bool:
    # detect_format rejects NaN/Infinity; fence conversion accepts them, and YAML would misread them.
    try:
        return isinstance(json.loads(content), (dict, list))
    except ValueError:
        return False


def _is_json_lines(content: str) -> bool:
    records = [line for line in _split_lines(content) if line.strip()]
    if len(records) < 2:
        return False
    try:
        return all(isinstance(json.loads(line), (dict, list)) for line in records)
    except ValueError:
        return False


## @ingroup python_scriptor_fences
def detect_fence_format(fence: Fence | str) -> FenceFormat | None:
    """Identify a fence's format from its language tag, then its content.

    Return None when the format is unknown or ambiguous; detection never guesses.
    Raise `TypeError` for an input that is neither a fence nor text. Content
    inspection can raise `RecursionError` for very deeply nested data.
    """
    content = fence.content if isinstance(fence, Fence) else fence
    if isinstance(fence, Fence):
        tagged = _LANGUAGE_TAGS.get(fence.language.lower())
        if tagged is not None:
            return tagged

    detected = detect_format(content).format
    if detected is ContentFormat.JSON:
        return FenceFormat.JSON
    if detected is ContentFormat.INI:
        return FenceFormat.INI
    if detected is ContentFormat.ENV:
        return FenceFormat.ENV
    if _is_json_container(content):
        return FenceFormat.JSON
    if _is_json_lines(content):
        return FenceFormat.JSON_LINES
    if XML.looks_like(content):
        return FenceFormat.XML

    matches = [
        format_value
        for format_value, module in (
            (FenceFormat.PYTHON, Python),
            (FenceFormat.CPP, CPP),
            (FenceFormat.LUA, Lua),
        )
        if module.looks_like(content)
    ]
    if matches:
        return matches[0] if len(matches) == 1 else None
    # YAML accepts almost any text, so it is tried last and only for mappings and sequences.
    return FenceFormat.YAML if YAML.looks_like(content) else None
