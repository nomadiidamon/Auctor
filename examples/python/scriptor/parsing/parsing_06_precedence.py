"""
@example parsing_06_precedence.py
Order of evidence: explicit hint, then filename extension, then content inspection.
"""

from Auctor.Scriptor.Parsing import detect_format

json_content = '{"a": 1}'

print("content only:", detect_format(json_content).format.value)
print("filename beats content:", detect_format(json_content, filename="app.ini").format.value)
print("hint beats filename:", detect_format(json_content, filename="app.ini", format_hint="env").format.value)

# An unrecognized extension does not block content inspection.
print("unknown extension falls through:", detect_format(json_content, filename="data.bin").format.value)

# A filename can settle assignment-only content that content alone cannot.
assignments = "A=1\nB=2\n"
print("assignments alone:", detect_format(assignments).status.value)
print("assignments in .env:", detect_format(assignments, filename=".env").format.value)
print("assignments in .ini:", detect_format(assignments, filename="a.ini").format.value)
