"""
@example json_04_json_lines.py
JSON Lines: one JSON value per line, handy for logs and batches of records.
"""

from Auctor.Scriptor.JSON import parse_json_lines, serialize_json_lines

records = [{"id": 1, "ok": True}, [2, 3], None]
text = serialize_json_lines(records)
print("serialized:")
print(text, end="")
print("ends with newline:", text.endswith("\n"))
print("empty input:", repr(serialize_json_lines([])))

# Blank lines between records are ignored when reading.
messy = '\n{"id": 1}\n\n   \n{"id": 2}\r\n'
print("parsed:", parse_json_lines(messy))

# Only a newline ends a record, so U+2028 inside a string is safe.
print("separator inside string:", parse_json_lines('{"a": "x\u2028y"}\n'))

# Strict mode applies per record.
try:
    parse_json_lines('{"a": 1}\n{"b": NaN}\n', strict=True)
except ValueError as error:
    print("strict:", error)
