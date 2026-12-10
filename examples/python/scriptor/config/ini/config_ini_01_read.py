"""
@example config_ini_01_read.py
Read option values from a section, with fallbacks for anything missing.
"""

from Auctor.Scriptor.Config.INI import get_value

content = """\
[DEFAULT]
region = eu

[service]
Enabled = true
timeout : 30   ; seconds
empty =

[other]
key = value
"""

print("plain:", get_value(content, "service", "Enabled"))
print("keys are case-insensitive:", get_value(content, "service", "enabled"))
print("colon delimiter and inline comment:", get_value(content, "service", "timeout"))
print("empty value:", repr(get_value(content, "service", "empty")))
print("inherited from DEFAULT:", get_value(content, "other", "region"))

print("missing option:", get_value(content, "service", "missing", "fallback"))
print("missing section:", get_value(content, "nowhere", "key", "fallback"))
