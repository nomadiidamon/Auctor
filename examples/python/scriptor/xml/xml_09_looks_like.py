"""
@example xml_09_looks_like.py
looks_like is true only for a well-formed XML document that starts with '<'.
"""

from Auctor.Scriptor.XML import TAGS, looks_like

print("fence tags:", sorted(TAGS))

samples = {
    "element": "<a><b>1</b></a>",
    "with declaration": '<?xml version="1.0" encoding="UTF-8"?>\n<a x="1"/>\n',
    "leading whitespace": "  <a/>\n",
    "unclosed element": "<a>unclosed",
    "DOCTYPE (refused)": "<!DOCTYPE a><a/>",
    "plain text": "plain",
    "empty": "",
    "comparison": "a < b",
    "HTML fragment with unclosed tag": "<p>one<br>two</p>",
}

for label, content in samples.items():
    print(f"{label}: {looks_like(content)}")
