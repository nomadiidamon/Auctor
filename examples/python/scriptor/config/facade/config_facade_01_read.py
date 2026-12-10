"""
@example config_facade_01_read.py
The facade detects the format for you: one get_value for JSON, INI, and ENV content.
"""

from Auctor.Scriptor.Config import get_value

print("JSON:", get_value('{"name": "Auctor"}', "name"))
print("INI (section required):", get_value("[service]\nenabled = true\n", "enabled", section="service"))
print("ENV with a hint:", get_value("HOST=localhost\n", "HOST", format_hint="env"))

# Fallbacks work for every format.
print("JSON fallback:", get_value('{"a": 1}', "b", default="none"))
print("INI fallback:", get_value("[s]\na=1\n", "b", section="s", default="none"))
print("ENV fallback:", get_value("A=1\n", "B", format_hint="env", default="none"))
