"""
@example config_env_07_errors.py
Failure modes: missing keys, duplicates, invalid names, line breaks in values, wrong types.
"""

from Auctor.Scriptor.Config.ENV import add_entry, get_value, remove_entry, set_value

content = "TOKEN=old\nOTHER=1\n"

for label, action in {
    "set missing key": lambda: set_value(content, "MISSING", "x"),
    "remove missing key": lambda: remove_entry(content, "MISSING"),
    "add existing key": lambda: add_entry(content, "TOKEN", "duplicate"),
}.items():
    try:
        action()
    except KeyError as error:
        print(f"{label}: KeyError {error}")

for label, action in {
    "key starting with a digit": lambda: get_value("1TOKEN=x", "1TOKEN"),
    "key with a dash": lambda: add_entry(content, "BAD-KEY", "x"),
    "newline in value": lambda: add_entry(content, "NEW", "1\nINJECTED=2"),
    "carriage return in value": lambda: set_value(content, "TOKEN", "1\rINJECTED=2"),
}.items():
    try:
        action()
    except ValueError as error:
        print(f"{label}: ValueError - {error}")

for label, action in {
    "integer value": lambda: set_value(content, "TOKEN", 1),
    "bytes content": lambda: get_value(b"A=1", "A"),
}.items():
    try:
        action()
    except TypeError as error:
        print(f"{label}: TypeError - {error}")
