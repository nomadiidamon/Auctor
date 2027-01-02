## @file python/src/Auctor/Scriptor/_contract.py
## @ingroup python_scriptor_contract
## @brief Shared types for Scriptor's in-memory content operations.

"""Shared types for Scriptor's in-memory content operations."""

from dataclasses import dataclass
from enum import Enum


## @class ContentFormat
## @ingroup python_scriptor_contract
class ContentFormat(str, Enum):
    """Configuration formats supported by Scriptor helpers."""

    ## @brief JSON content format.
    ## @var JSON
    ## @ingroup python_scriptor_contract
    JSON = "json"
    ## @brief INI content format.
    ## @var INI
    ## @ingroup python_scriptor_contract
    INI = "ini"
    ## @brief ENV assignment content format.
    ## @var ENV
    ## @ingroup python_scriptor_contract
    ENV = "env"


## @class DetectionStatus
## @ingroup python_scriptor_contract
class DetectionStatus(str, Enum):
    """Outcome of attempting to identify a content format."""

    ## @brief One supported format was detected.
    ## @var DETECTED
    ## @ingroup python_scriptor_contract
    DETECTED = "detected"
    ## @brief No supported format was detected.
    ## @var UNKNOWN
    ## @ingroup python_scriptor_contract
    UNKNOWN = "unknown"
    ## @brief Multiple candidate formats were detected.
    ## @var AMBIGUOUS
    ## @ingroup python_scriptor_contract
    AMBIGUOUS = "ambiguous"


## @class FormatDetection
## @ingroup python_scriptor_contract
@dataclass(frozen=True)
class FormatDetection:
    """Represent a detected format, ambiguity candidates, or an unknown result.

    Set ``format`` for a detected result, ``candidates`` for an ambiguous
    result, or neither for an unknown result. Detection never guesses.
    Construction raises ``ValueError`` if both are set, or if the candidates are
    a single format or contain duplicates.
    """

    ## @brief Detected format, or None when detection is not conclusive.
    ## @var format
    ## @ingroup python_scriptor_contract
    format: ContentFormat | None = None
    ## @brief Candidate formats for an ambiguous detection.
    ## @var candidates
    ## @ingroup python_scriptor_contract
    candidates: tuple[ContentFormat, ...] = ()

    def __post_init__(self) -> None:
        if self.format is not None and self.candidates:
            raise ValueError("a detected format cannot also have candidates")
        if len(self.candidates) == 1:
            raise ValueError("ambiguous results require at least two candidates")
        if len(set(self.candidates)) != len(self.candidates):
            raise ValueError("format candidates must be unique")

    ## @brief Return the status represented by this format-detection result.
    ## @ingroup python_scriptor_contract
    @property
    def status(self) -> DetectionStatus:
        """Return DETECTED for a format, AMBIGUOUS for candidates, or UNKNOWN otherwise."""
        if self.format is not None:
            return DetectionStatus.DETECTED
        if self.candidates:
            return DetectionStatus.AMBIGUOUS
        return DetectionStatus.UNKNOWN


## @class ScriptorError
## @ingroup python_scriptor_contract
class ScriptorError(Exception):
    """Base exception for Scriptor-specific operation failures."""


## @class UnsupportedOperationError
## @ingroup python_scriptor_contract
class UnsupportedOperationError(ScriptorError):
    """Raised when a format helper does not support a requested operation."""


## @class FormatDetectionError
## @ingroup python_scriptor_contract
class FormatDetectionError(ScriptorError):
    """Raised when content does not identify one unambiguous supported format."""

    ## @ingroup python_scriptor_contract
    def __init__(self, detection: FormatDetection) -> None:
        self.detection = detection
        super().__init__(f"content format is {detection.status.value}")
