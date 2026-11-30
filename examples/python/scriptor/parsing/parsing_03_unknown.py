"""
@example parsing_03_unknown.py
Content that matches nothing is reported as unknown, with no format and no candidates.
"""

from Auctor.Scriptor.Parsing import detect_format

samples = {
    "prose": "just some words",
    "empty string": "",
    "whitespace only": "   \n\t\n",
    "comments only": "# nothing here\n; or here\n",
    "broken json": '{"a": 1,}',
    "no content given": None,
}

for label, content in samples.items():
    detection = detect_format(content)
    print(f"{label}: {detection.status.value} format={detection.format} candidates={detection.candidates}")
