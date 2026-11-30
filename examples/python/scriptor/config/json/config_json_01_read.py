"""
@example config_json_01_read.py
Read top-level values from JSON object content, with an optional fallback.
"""

from Auctor.Scriptor.Config.JSON import get_value

content = '{ "name" : "Auctor", "enabled": false, "limits": {"max": 3}, "missing_ok": null }'

print("string:", get_value(content, "name"))
print("boolean:", get_value(content, "enabled"))
print("nested value as a whole:", get_value(content, "limits"))

# A stored null is returned as None; the default applies only to absent keys.
print("null value:", get_value(content, "missing_ok", "fallback"))
print("absent key:", get_value(content, "timeout", "fallback"))

# Only top-level keys are addressed; use Auctor.Scriptor.JSON pointers for nesting.
print("dotted path is not special:", get_value(content, "limits.max", "not found"))
