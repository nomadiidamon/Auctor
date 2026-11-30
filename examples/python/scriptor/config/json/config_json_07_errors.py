"""
@example config_json_07_errors.py
Failure modes: missing keys, malformed or non-object content, non-standard numbers, wrong types.
"""

import json

from Auctor.Scriptor.Config.JSON import add_entry, get_value, remove_entry, set_value

content = '{"present": 1}'

for label, action in {
    "set missing key": lambda: set_value(content, "missing", 1),
    "remove missing key": lambda: remove_entry(content, "missing"),
    "add duplicate key": lambda: add_entry(content, "present", 2),
}.items():
    try:
        action()
    except KeyError as error:
        print(f"{label}: KeyError {error}")

for label, bad in {
    "trailing comma": '{"a": 1,}',
    "not JSON": "not json",
}.items():
    try:
        get_value(bad, "a")
    except json.JSONDecodeError as error:
        print(f"{label}: JSONDecodeError - {error.msg}")

# Only objects are configuration content.
try:
    get_value("[1, 2]", "a")
except TypeError as error:
    print("array content:", error)

# Only standard JSON is accepted, in both directions.
for label, action in {
    "NaN in content": lambda: get_value('{"a": NaN}', "a"),
    "NaN as a new value": lambda: set_value(content, "present", float("nan")),
}.items():
    try:
        action()
    except ValueError as error:
        print(f"{label}: ValueError - {error}")

for label, action in {
    "bytes content": lambda: get_value(b'{"a": 1}', "a"),
    "non-string key": lambda: get_value(content, 1),
}.items():
    try:
        action()
    except TypeError as error:
        print(f"{label}: TypeError - {error}")
