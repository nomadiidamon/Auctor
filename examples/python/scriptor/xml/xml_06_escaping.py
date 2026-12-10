"""
@example xml_06_escaping.py
Special characters are escaped on output and restored on input.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.XML import parse_xml, serialize_xml

data = {"a": {"b": 'x < y & "z"', "@q": "a&b<c", "c": "plain text"}}
xml = serialize_xml(data)
print(xml, end="")
print("round trip equal:", parse_xml(xml) == data)

# Control characters other than tab, newline, and carriage return cannot appear in XML 1.0.
for label, bad in {"text": {"a": "x\x01y"}, "attribute": {"a": {"@q": "x\x00"}}}.items():
    try:
        serialize_xml(bad)
    except UnsupportedOperationError as error:
        print(f"control character in {label}: {error}")
