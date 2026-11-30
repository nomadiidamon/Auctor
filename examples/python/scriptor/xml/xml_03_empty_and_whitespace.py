"""
@example xml_03_empty_and_whitespace.py
Empty elements and whitespace-only text both read as None.
"""

from Auctor.Scriptor.XML import parse_xml

print("self-closing:", parse_xml("<a><b/></a>"))
print("empty pair:", parse_xml("<a><b></b></a>"))
print("whitespace only:", parse_xml("<a><b>   </b></a>"))
print("indentation between elements is ignored:", parse_xml("<a>\n  <b>1</b>\n  <c>2</c>\n</a>"))
print("text is trimmed:", parse_xml("<a><b>  padded  </b></a>"))
print("empty root:", parse_xml("<a/>"))
