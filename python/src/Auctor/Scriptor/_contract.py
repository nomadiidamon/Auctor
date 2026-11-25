"""Shared types for Scriptor's in-memory content operations."""

from dataclasses import dataclass
from enum import Enum


class ContentFormat(str, Enum):
	"""Configuration formats supported by Scriptor helpers."""

	JSON = "json"
	INI = "ini"
	ENV = "env"


class DetectionStatus(str, Enum):
	"""Outcome of attempting to identify a content format."""

	DETECTED = "detected"
	UNKNOWN = "unknown"
	AMBIGUOUS = "ambiguous"


@dataclass(frozen=True)
class FormatDetection:
	"""Represent a detected format, ambiguity candidates, or an unknown result.

	Set ``format`` for a detected result, ``candidates`` for an ambiguous
	result, or neither for an unknown result. Detection never guesses.
	"""

	format: ContentFormat | None = None
	candidates: tuple[ContentFormat, ...] = ()

	def __post_init__(self) -> None:
		if self.format is not None and self.candidates:
			raise ValueError("a detected format cannot also have candidates")
		if len(self.candidates) == 1:
			raise ValueError("ambiguous results require at least two candidates")
		if len(set(self.candidates)) != len(self.candidates):
			raise ValueError("format candidates must be unique")

	@property
	def status(self) -> DetectionStatus:
		if self.format is not None:
			return DetectionStatus.DETECTED
		if self.candidates:
			return DetectionStatus.AMBIGUOUS
		return DetectionStatus.UNKNOWN


class ScriptorError(Exception):
	"""Base exception for Scriptor-specific operation failures."""


class UnsupportedOperationError(ScriptorError):
	"""Raised when a format helper does not support a requested operation."""


class FormatDetectionError(ScriptorError):
	"""Raised when content does not identify one unambiguous supported format."""

	def __init__(self, detection: FormatDetection) -> None:
		self.detection = detection
		super().__init__(f"content format is {detection.status.value}")