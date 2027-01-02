## @file python/src/Auctor/Scriptor/Lines/_reader.py
## @ingroup python_scriptor_lines
## @brief Line-by-line reading of text held in memory.

"""Line-by-line reading of text held in memory."""

import re

# Only CR, LF, and CRLF end a line; str.splitlines also splits on form feeds and Unicode separators.
_LINE = re.compile(r"(?P<body>[^\r\n]*)(?P<end>\r\n|\n|\r)?")


## @class LineReader
## @ingroup python_scriptor_lines
class LineReader:
    """Read the lines of a string one at a time.

    Lines end at ``\\n``, ``\\r\\n``, or ``\\r`` and nothing else, so other
    separators stay inside their line. With ``keepends=True`` (the default) each
    line keeps its terminator and joining every line rebuilds the text exactly.
    Text that ends with a line break has no trailing empty line.

    Construction raises ``TypeError`` unless given a string. Reading cannot
    fail: the end of the text is reported with ``None``, not an exception. The reader holds the text it was
    given, so memory use equals the text size.
    """

    ## @ingroup python_scriptor_lines
    def __init__(self, text: str, *, keepends: bool = True) -> None:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        self._text = text
        self._keepends = keepends
        self._offset = 0
        self._line_number = 0

    ## @ingroup python_scriptor_lines
    @property
    def line_number(self) -> int:
        """Return the number of lines read, also the 1-based number of the last line."""
        return self._line_number

    ## @ingroup python_scriptor_lines
    @property
    def is_exhausted(self) -> bool:
        """Return ``True`` when no line remains to be read."""
        return self._offset >= len(self._text)

    def _next(self) -> tuple[str, int] | None:
        if self.is_exhausted:
            return None
        match = _LINE.match(self._text, self._offset)
        assert match is not None  # the pattern matches any position, including empty
        line = match.group() if self._keepends else match["body"]
        return line, match.end()

    ## @ingroup python_scriptor_lines
    def read_next_line(self) -> str | None:
        """Return the next line and advance, or ``None`` at the end of the text."""
        result = self._next()
        if result is None:
            return None
        line, self._offset = result
        self._line_number += 1
        return line

    ## @ingroup python_scriptor_lines
    def peek_line(self) -> str | None:
        """Return the next line without advancing, or ``None`` at the end of the text."""
        result = self._next()
        return None if result is None else result[0]

    ## @ingroup python_scriptor_lines
    def reset(self) -> None:
        """Return to the start of the text."""
        self._offset = 0
        self._line_number = 0
