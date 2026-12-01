"""Line-by-line reading of text held in memory."""

import re

# Only CR, LF, and CRLF end a line; str.splitlines also splits on form feeds and Unicode separators.
_LINE = re.compile(r"(?P<body>[^\r\n]*)(?P<end>\r\n|\n|\r)?")


class LineReader:
	"""Read the lines of a string one at a time.

	Lines end at ``\\n``, ``\\r\\n``, or ``\\r`` and nothing else, so other
	separators stay inside their line. With ``keepends=True`` (the default) each
	line keeps its terminator and joining every line rebuilds the text exactly.
	Text that ends with a line break has no trailing empty line.

	Construction takes a string and reading cannot fail: the end of the text is
	reported with ``None``, not an exception. The reader holds the text it was
	given, so memory use equals the text size.
	"""

	def __init__(self, text: str, *, keepends: bool = True) -> None:
		if not isinstance(text, str):
			raise TypeError("text must be a string")
		self._text = text
		self._keepends = keepends
		self._offset = 0
		self._line_number = 0

	@property
	def line_number(self) -> int:
		"""Number of lines read so far, which is also the 1-based number of the last line read."""
		return self._line_number

	@property
	def is_exhausted(self) -> bool:
		"""``True`` when no line remains to be read."""
		return self._offset >= len(self._text)

	def _next(self) -> tuple[str, int] | None:
		if self.is_exhausted:
			return None
		match = _LINE.match(self._text, self._offset)
		line = match.group() if self._keepends else match["body"]
		return line, match.end()

	def read_next_line(self) -> str | None:
		"""Return the next line and advance, or ``None`` at the end of the text."""
		result = self._next()
		if result is None:
			return None
		line, self._offset = result
		self._line_number += 1
		return line

	def peek_line(self) -> str | None:
		"""Return the next line without advancing, or ``None`` at the end of the text."""
		result = self._next()
		return None if result is None else result[0]

	def reset(self) -> None:
		"""Return to the start of the text."""
		self._offset = 0
		self._line_number = 0
