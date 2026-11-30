"""
@example json_02_strict.py
Strict mode rejects NaN and infinity, which standard JSON cannot express.
"""

from Auctor.Scriptor.JSON import parse_json, serialize_json

# The default is permissive for compatibility with Python's json module.
print("permissive parse:", parse_json('{"x": NaN}'))
print("permissive serialize:", serialize_json({"x": float("inf")}))

for label, action in {
    "strict parse NaN": lambda: parse_json('{"x": NaN}', strict=True),
    "strict parse Infinity": lambda: parse_json("[Infinity]", strict=True),
    "strict serialize nan": lambda: serialize_json({"x": float("nan")}, strict=True),
}.items():
    try:
        action()
    except ValueError as error:
        print(f"{label}: rejected - {error}")

print("strict with normal numbers:", parse_json('{"x": 1.5}', strict=True))
