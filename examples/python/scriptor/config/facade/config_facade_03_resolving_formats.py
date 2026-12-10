"""
@example config_facade_03_resolving_formats.py
Resolve assignment-only content with a hint or a filename; an explicit hint wins over the filename.
"""

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Config import get_value

content = "MODE=dev\n"

try:
    get_value(content, "MODE")
except FormatDetectionError as error:
    candidates = [candidate.value for candidate in error.detection.candidates]
    print("no hint:", error, candidates)

print("filename .env:", get_value(content, "MODE", filename=".env"))
print("hint env:", get_value(content, "MODE", format_hint="env"))
print("hint ini with a section:", get_value("[s]\nMODE=dev\n", "MODE", format_hint="ini", section="s"))

# The hint beats the filename: this content is read as ENV despite the .json name.
print("hint over filename:", get_value(content, "MODE", format_hint="env", filename="settings.json"))

# Nothing here touches the filesystem: the filename is only a label.
print("filename need not exist:", get_value('{"a": 1}', "a", filename="/no/such/file.json"))
