"""
@example parsing_05_hint.py
An explicit format hint resolves ambiguity; strings are accepted case-insensitively.
"""

from Auctor.Scriptor import ContentFormat
from Auctor.Scriptor.Parsing import detect_format

content = "HOST=localhost\n"

print("no hint:", detect_format(content).status.value)
print("hint 'env':", detect_format(content, format_hint="env").format.value)
print("hint 'INI':", detect_format(content, format_hint="INI").format.value)
print("hint enum:", detect_format(content, format_hint=ContentFormat.ENV).format.value)

# A hint is trusted: content is not checked against it.
print("hint contradicts content:", detect_format("[1, 2]", format_hint="ini").format.value)

try:
    detect_format(content, format_hint="toml")
except ValueError as error:
    print("unsupported hint:", error)
