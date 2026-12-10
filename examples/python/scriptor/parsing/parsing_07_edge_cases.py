"""
@example parsing_07_edge_cases.py
Corner cases: non-standard JSON constants, scalar JSON, duplicate sections, and bad argument types.
"""

from Auctor.Scriptor.Parsing import detect_format

samples = {
    "NaN is not standard JSON": '{"a": NaN}',
    "scalar JSON": "42",
    "section with no options": "[empty]\n",
    "section with a bare flag": "[s]\nflag\n",
    "duplicate section": "[s]\na=1\n[s]\nb=2\n",
    "assignment plus prose": "A=1\nnot an assignment\n",
}

for label, content in samples.items():
    detection = detect_format(content)
    outcome = detection.format.value if detection.format else detection.status.value
    print(f"{label}: {outcome}")

for label, arguments in {"bytes content": {"content": b"{}"}, "non-string filename": {"filename": 5}}.items():
    try:
        detect_format(**arguments)
    except TypeError as error:
        print(f"{label}: {error}")
