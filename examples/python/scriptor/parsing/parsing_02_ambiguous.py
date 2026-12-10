"""
@example parsing_02_ambiguous.py
Assignment-only content could be INI or ENV, so detection reports both instead of guessing.
"""

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Parsing import detect_format

detection = detect_format("HOST=localhost\nPORT=8080\n")
print("status:", detection.status.value)
print("format:", detection.format)
print("candidates:", [candidate.value for candidate in detection.candidates])

# Comments do not change the answer: the data lines are still assignments.
commented = detect_format("# defaults\nexport MODE=dev\n")
print("with comment and export:", commented.status.value)

# A caller that needs one answer decides how to resolve it (see parsing_05_hint).
if detection.format is None:
    print("error message would be:", FormatDetectionError(detection))
