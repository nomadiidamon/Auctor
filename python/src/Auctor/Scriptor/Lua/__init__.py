"""Lua source recognition for in-memory content."""

import re

TAGS = frozenset({"lua"})

_MARKERS = (
	re.compile(r"^[ \t]*local[ \t]+(?:function[ \t]+)?[A-Za-z_]\w*", re.MULTILINE),
	re.compile(r"^[ \t]*(?:local[ \t]+)?function[ \t]+[A-Za-z_][\w.:]*[ \t]*\(", re.MULTILINE),
	re.compile(r"\brequire[ \t]*\(?[ \t]*[\"']"),
)


def looks_like(content: str) -> bool:
	"""Return True when content contains a strong Lua marker."""
	return any(marker.search(content) for marker in _MARKERS)


__all__ = ["TAGS", "looks_like"]
