## @file python/src/Auctor/Scriptor/CPP/__init__.py
## @ingroup python_scriptor_cpp
## @brief C++ source recognition for in-memory content.

"""C++ source recognition for in-memory content."""

import re

# Tags cover source (.cpp, .cc, .cxx), header (.hpp, .hxx, .hh, .h) and template (.tpp, .ipp) files.
## @brief C++ language tags recognized by Scriptor.
## @ingroup python_scriptor_cpp
TAGS = frozenset({"cpp", "c++", "cc", "cxx", "hpp", "hxx", "hh", "h", "tpp", "ipp"})

_MARKERS = (
    re.compile(r"^[ \t]*#[ \t]*include[ \t]*[<\"]", re.MULTILINE),
    re.compile(r"^[ \t]*#[ \t]*pragma[ \t]+once\b", re.MULTILINE),
    re.compile(r"\bstd::\w+"),
    re.compile(r"^[ \t]*(?:using[ \t]+namespace|namespace)[ \t]+\w+", re.MULTILINE),
    re.compile(r"\btemplate[ \t]*<"),
    re.compile(r"^[ \t]*(?:public|private|protected)[ \t]*:", re.MULTILINE),
    re.compile(r"\b(?:constexpr|nullptr)\b"),
)


## @ingroup python_scriptor_cpp
def looks_like(content: str) -> bool:
    """Return True when content contains a strong C++ marker.

    Raise `TypeError` if `content` is not text.
    """
    return any(marker.search(content) for marker in _MARKERS)


__all__ = ["TAGS", "looks_like"]
