## @file python/src/Auctor/Scriptor/__init__.py
## @ingroup python_scriptor
## @brief Scriptor: structured data, configuration, parsing, and fences in memory.

"""Scriptor: structured data, configuration, parsing, and fences in memory."""

from ._contract import (
    ContentFormat,
    DetectionStatus,
    FormatDetection,
    FormatDetectionError,
    ScriptorError,
    UnsupportedOperationError,
)

__all__ = [
    "ContentFormat",
    "DetectionStatus",
    "FormatDetectionError",
    "FormatDetection",
    "ScriptorError",
    "UnsupportedOperationError",
]
