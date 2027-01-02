"""
@example yaml_03_errors.py
Invalid YAML raises ValueError; values YAML cannot represent raise UnsupportedOperationError.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.YAML import parse_yaml, serialize_yaml

for label, content in {
    "bad indentation": "a:\n  b: 1\n c: 2\n",
    "unclosed flow list": "[1, 2",
    "tab indentation": "a:\n\tb: 1\n",
    "two documents": "a: 1\n---\nb: 2\n",
}.items():
    try:
        parse_yaml(content)
    except ValueError as error:
        print(f"{label}: ValueError - {str(error).splitlines()[0]}")


class Custom:
    pass


for label, value in {
    "arbitrary object": object(),
    "custom class instance": Custom(),
    "function": len,
}.items():
    try:
        serialize_yaml(value)
    except UnsupportedOperationError:
        print(f"{label}: UnsupportedOperationError")

# Tuples and sets have YAML forms, so they are written rather than refused.
print("tuple:", repr(serialize_yaml((1, 2))))
print("set:", repr(serialize_yaml({"a"})))
