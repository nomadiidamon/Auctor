"""
@example xml_11_fence_conversion.py
Convert XML to and from the other data formats, directly and inside a document.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences

xml = "<a><b>1</b></a>"
print("XML -> JSON:")
print(convert_content(xml, FenceFormat.JSON, source=FenceFormat.XML), end="")
print("XML -> INI:")
print(convert_content(xml, FenceFormat.INI, source=FenceFormat.XML), end="")
print("XML -> ENV:")
print(convert_content(xml, FenceFormat.ENV, source=FenceFormat.XML), end="")

print("INI -> XML:")
print(convert_content("[s]\nk = v\n", FenceFormat.XML), end="")
print("ENV -> XML (several top-level entries are wrapped in <root>):")
print(convert_content("A=1\nB=x\n", FenceFormat.XML, source=FenceFormat.ENV), end="")

document = '```json\n{"cfg": {"@v": 1, "k": "x"}}\n```\n'
print("document to XML:")
print(convert_fences(document, FenceFormat.XML), end="")

# Attributes survive a JSON round trip through the @ convention.
as_xml = convert_content('{"cfg": {"@v": 1, "k": "x"}}', FenceFormat.XML)
print("attribute written as:", as_xml.splitlines()[0])
