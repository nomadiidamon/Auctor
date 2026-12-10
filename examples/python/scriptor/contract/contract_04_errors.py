"""
@example contract_04_errors.py
Scriptor's exception family: catch ScriptorError for any Scriptor-specific failure.
"""

from Auctor.Scriptor import (
    FormatDetection,
    FormatDetectionError,
    ScriptorError,
    UnsupportedOperationError,
)
from Auctor.Scriptor.Fences import convert_content

print("FormatDetectionError is a ScriptorError:", issubclass(FormatDetectionError, ScriptorError))
print("UnsupportedOperationError is a ScriptorError:", issubclass(UnsupportedOperationError, ScriptorError))

# FormatDetectionError keeps the full detection result for the caller.
try:
    raise FormatDetectionError(FormatDetection())
except ScriptorError as error:
    print("message:", error)
    print("status:", error.detection.status.value)

# Unsupported operations come from helpers that cannot represent the data.
try:
    convert_content("[1, 2]", "env")
except ScriptorError as error:
    print("caught as ScriptorError:", type(error).__name__, "-", error)
