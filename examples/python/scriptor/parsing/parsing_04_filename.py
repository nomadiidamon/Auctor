"""
@example parsing_04_filename.py
A recognized file extension decides the format without reading the file.
"""

from Auctor.Scriptor.Parsing import detect_format

names = [
    "settings.json",
    "SETTINGS.JSON",
    "app.ini",
    "app.cfg",
    "app.conf",
    ".env",
    ".env.local",
    "production.env",
    "/etc/app/service.json",
    "notes.txt",
]

for name in names:
    detection = detect_format(filename=name)
    result = detection.format.value if detection.format else detection.status.value
    print(f"{name}: {result}")

# The named file is never opened; the name alone is enough.
print("missing file is fine:", detect_format(filename="does/not/exist.json").format.value)
