## @file python/src/Auctor/Scriptor/Lua/__init__.py
## @ingroup python_scriptor_lua
## @brief Lua source recognition for in-memory content.

"""Lua source recognition for in-memory content."""

import re

## @brief Lua language tags recognized by Scriptor.
## @ingroup python_scriptor_lua
TAGS = frozenset({"lua"})

_MARKERS = (
    re.compile(r"^[ \t]*local[ \t]+(?:function[ \t]+)?[A-Za-z_]\w*", re.MULTILINE),
    re.compile(r"^[ \t]*(?:local[ \t]+)?function[ \t]+[A-Za-z_][\w.:]*[ \t]*\(", re.MULTILINE),
    re.compile(r"\brequire[ \t]*\(?[ \t]*[\"']"),
)


## @ingroup python_scriptor_lua
def looks_like(content: str) -> bool:
    """Return True when content contains a strong Lua marker.

    Raise `TypeError` if `content` is not text.
    """
    return any(marker.search(content) for marker in _MARKERS)


__all__ = ["TAGS", "looks_like"]
