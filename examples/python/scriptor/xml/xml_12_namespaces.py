"""
@example xml_12_namespaces.py
Namespaced tags are read as '{uri}tag' keys, which XML output refuses to write back.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.XML import parse_xml, serialize_xml

xml = '<root xmlns:x="http://example.com/ns"><x:item>1</x:item><plain>2</plain></root>'
parsed = parse_xml(xml)
print("parsed:", parsed)

try:
    serialize_xml(parsed)
except UnsupportedOperationError as error:
    print("serialize:", error)

# Convert to a data format instead when namespaces matter; keys keep their full names.
print("keys:", list(parsed["root"]))
