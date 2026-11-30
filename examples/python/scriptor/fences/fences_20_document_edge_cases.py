"""
@example fences_20_document_edge_cases.py
Document conversion edge cases: no final newline, CRLF, no fences, and a mixed-format document.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_fences

# A missing final newline stays missing.
print("no final newline:", repr(convert_fences('```json\n{"a": 1}\n```', FenceFormat.YAML)))

# CRLF documents keep their line endings.
print("CRLF:", repr(convert_fences('```json\r\n{"a": 1}\r\n```\r\n', FenceFormat.YAML)))

# Text without fences is returned as is.
print("no fences:", repr(convert_fences("nothing to do\n", FenceFormat.JSON)))

# Extra info on the opening line survives.
print("info kept:", repr(convert_fences('```json title="a.json"\n{"a": 1}\n```\n', FenceFormat.INI)))

# Two adjacent fences of different formats both convert, each from its own format.
mixed = '```json\n{"a": 1}\n```\n```yaml\nb: 2\n```\n'
print("mixed formats to JSON:")
print(convert_fences(mixed, FenceFormat.JSON), end="")

# A fence already in the target format is left byte-for-byte alone.
already = "```yml\na:   1\n```\n"
print("already YAML untouched:", convert_fences(already, FenceFormat.YAML) == already)

# An unclosed fence is converted and stays unclosed.
print("unclosed:", repr(convert_fences('```json\n{"a": 1}\n', FenceFormat.YAML)))
