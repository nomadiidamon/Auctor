"""
@example config_facade_04_errors.py
Facade failures: undetectable formats, a missing INI section, and errors passed through from the format helpers.
"""

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Config import add_entry, get_value, remove_entry, set_value

for label, content in {"unknown content": "just words", "empty content": ""}.items():
    try:
        get_value(content, "key")
    except FormatDetectionError as error:
        print(f"{label}: {error} (status {error.detection.status.value})")

try:
    get_value("A=1\nB=2\n", "A")
except FormatDetectionError as error:
    print("ambiguous content:", error, [c.value for c in error.detection.candidates])

# INI operations always need a section.
for name, action in {
    "get_value": lambda: get_value("[s]\na=1\n", "a"),
    "set_value": lambda: set_value("[s]\na=1\n", "a", "2"),
    "add_entry": lambda: add_entry("[s]\na=1\n", "b", "2"),
    "remove_entry": lambda: remove_entry("[s]\na=1\n", "a"),
}.items():
    try:
        action()
    except ValueError as error:
        print(f"{name} without a section: {error}")

# Errors from the chosen format helper pass through unchanged.
for label, action in {
    "JSON missing key": lambda: set_value('{"a": 1}', "b", 1),
    "ENV duplicate": lambda: add_entry("A=1\n", "A", "2", format_hint="env"),
    "bad hint": lambda: get_value("{}", "a", format_hint="toml"),
}.items():
    try:
        action()
    except (KeyError, ValueError) as error:
        print(f"{label}: {type(error).__name__} {error}")
