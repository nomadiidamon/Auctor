"""
@example xml_02_attributes_text_repeats.py
The mapping convention: attributes use an @ prefix, mixed text uses #text, repeated children become lists.
"""

from Auctor.Scriptor.XML import parse_xml

print("attributes:", parse_xml('<a id="7" kind="x"/>'))
print("attributes and children:", parse_xml('<a id="7"><b>1</b></a>'))
print("mixed text:", parse_xml('<a id="7">hello<b>1</b></a>'))
print("repeated children:", parse_xml("<a><i>1</i><i>2</i><i>3</i></a>"))

# A single child is a plain value, not a one-item list, so the shape depends on the input.
print("one child:", parse_xml("<a><i>1</i></a>"))

# Different tags interleaved keep their own lists.
print("interleaved:", parse_xml("<a><x>1</x><y>2</y><x>3</x></a>"))
