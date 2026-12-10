"""
@example contract_01_formats.py
The shared format enums: the config formats Scriptor edits and the outcomes of detection.
"""

from Auctor.Scriptor import ContentFormat, DetectionStatus

print("content formats:", [member.value for member in ContentFormat])
print("detection statuses:", [member.value for member in DetectionStatus])

# Both are str enums, so they compare equal to their plain string values.
print("JSON == 'json':", ContentFormat.JSON == "json")
print("lookup by value:", ContentFormat("ini"))
