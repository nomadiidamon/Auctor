"""
@example xml_04_serialize.py
Serialize mappings as indented XML, using the same conventions that parsing reads.
"""

from Auctor.Scriptor.XML import parse_xml, serialize_xml

data = {"a": {"@id": 7, "b": [1, 2], "c": None, "d": True, "#text": "t"}}
xml = serialize_xml(data)
print(xml, end="")

# Booleans become true/false and None becomes an empty element.
print("parsed back:", parse_xml(xml))

print(serialize_xml({"config": {"name": "Auctor", "paths": {"path": ["/usr", "/opt"]}}}), end="")
