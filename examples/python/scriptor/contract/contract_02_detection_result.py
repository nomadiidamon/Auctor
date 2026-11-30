"""
@example contract_02_detection_result.py
FormatDetection is an immutable result: detected, ambiguous, or unknown.
"""

import dataclasses

from Auctor.Scriptor import ContentFormat, FormatDetection

detected = FormatDetection(format=ContentFormat.JSON)
ambiguous = FormatDetection(candidates=(ContentFormat.INI, ContentFormat.ENV))
unknown = FormatDetection()

print("detected:", detected.status.value, detected.format.value)
print("ambiguous:", ambiguous.status.value, [candidate.value for candidate in ambiguous.candidates])
print("unknown:", unknown.status.value, unknown.format, unknown.candidates)

# Results are frozen; build a new one instead of changing an old one.
try:
    detected.format = ContentFormat.ENV
except dataclasses.FrozenInstanceError:
    print("frozen: cannot reassign format")
