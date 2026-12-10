"""
@example parsing_01_content.py
Detect a format by inspecting content alone.
"""

from Auctor.Scriptor.Parsing import detect_format

samples = {
    "json object": '{"name": "Auctor"}',
    "json array": "[1, 2, 3]",
    "ini with section": "[service]\nenabled = true\n",
    "ini with comment first": "# settings\n[service]\nenabled = true\n",
}

for label, content in samples.items():
    detection = detect_format(content)
    print(f"{label}: {detection.status.value} -> {detection.format.value}")
