"""
@example xml_01_parse.py
Parse XML into {root_tag: value}: child tags become keys and text-only elements become strings.
"""

from Auctor.Scriptor.XML import parse_xml

print("simple:", parse_xml("<a><b>1</b><c>x</c></a>"))
print("text only root:", parse_xml("<note>remember</note>"))
print("nested:", parse_xml("<a><b><c>deep</c></b></a>"))
print(
    "with declaration and comment:", parse_xml('<?xml version="1.0" encoding="utf-8"?><a><!-- ignored --><b>1</b></a>')
)
print("unicode:", parse_xml("<a>caf\u00e9</a>"))
print("escapes decoded:", parse_xml("<a>x &lt; y &amp; z</a>"))
print("CDATA:", parse_xml("<a><![CDATA[<raw & text>]]></a>"))
