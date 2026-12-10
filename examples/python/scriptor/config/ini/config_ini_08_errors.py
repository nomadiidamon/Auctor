"""
@example config_ini_08_errors.py
Failure modes: missing options, duplicates, malformed content, unsafe names and values.
"""

import configparser

from Auctor.Scriptor.Config.INI import add_entry, get_value, remove_entry, set_value

content = "[service]\nkey=value\n"

for label, action in {
    "set missing option": lambda: set_value(content, "service", "missing", "x"),
    "remove missing option": lambda: remove_entry(content, "service", "missing"),
    "set in missing section": lambda: set_value(content, "nowhere", "key", "x"),
    "add duplicate option": lambda: add_entry(content, "service", "key", "other"),
}.items():
    try:
        action()
    except KeyError as error:
        print(f"{label}: KeyError {error}")

try:
    get_value("not an option", "service", "key")
except configparser.Error as error:
    print("malformed content:", type(error).__name__)

# Values and names that would write extra lines or sections are refused.
for label, action in {
    "newline in value": lambda: set_value(content, "service", "key", "1\n[evil]\nx=1"),
    "delimiter in key": lambda: add_entry(content, "service", "a=b", "1"),
    "newline in key": lambda: add_entry(content, "service", "a\nb", "1"),
    "padded key": lambda: add_entry(content, "service", " padded ", "1"),
    "bracket in section": lambda: add_entry(content, "bad]name", "k", "1"),
    "empty section": lambda: add_entry(content, "", "k", "1"),
}.items():
    try:
        action()
    except ValueError as error:
        print(f"{label}: ValueError - {error}")

try:
    set_value(content, "service", "key", 1)
except TypeError as error:
    print("non-string value:", error)
