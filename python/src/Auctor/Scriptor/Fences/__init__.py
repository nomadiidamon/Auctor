## @file python/src/Auctor/Scriptor/Fences/__init__.py
## @ingroup python_scriptor_fences
## @brief Fenced block recognition and conversion.

"""Fenced block recognition and conversion."""

from ._convert import convert_content, convert_fence, convert_fences
from ._model import Fence, FenceFormat, detect_fence_format, find_fences

__all__ = [
    "Fence",
    "FenceFormat",
    "convert_content",
    "convert_fence",
    "convert_fences",
    "detect_fence_format",
    "find_fences",
]
