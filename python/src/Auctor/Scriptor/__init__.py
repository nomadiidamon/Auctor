"""Scriptor: structured data, configuration, parsing, and fences in memory."""

from ._contract import (
	ContentFormat,
	DetectionStatus,
	FormatDetectionError,
	FormatDetection,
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
