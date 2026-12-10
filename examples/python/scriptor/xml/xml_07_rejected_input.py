"""
@example xml_07_rejected_input.py
DOCTYPE and ENTITY declarations are refused, which closes the door on entity-expansion tricks; malformed XML is rejected.
"""

from Auctor.Scriptor.XML import parse_xml

for label, content in {
    "DOCTYPE with entity": '<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>',
    "lowercase doctype": "<!doctype a><a/>",
    "bare ENTITY": '<!ENTITY x "y"><a/>',
    "mismatched tags": "<a><b></a>",
    "unclosed": "<a>text",
    "no root": "",
    "two roots": "<a/><b/>",
    "text before root": "hello <a/>",
}.items():
    try:
        parse_xml(content)
    except ValueError as error:
        print(f"{label}: ValueError - {str(error)[:60]}")
