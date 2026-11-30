"""
@example config_ini_02_set_preserves_layout.py
Replace an option value while keeping its delimiter, indentation, inline comment, and neighbours.
"""

from Auctor.Scriptor.Config.INI import set_value

content = "# heading\n[service]\n  enabled : no  ; keep this\nother=1\n\n[other]\nkey = value\n"

updated = set_value(content, "service", "enabled", "yes")
print("original:")
print(content, end="")
print("updated:")
print(updated, end="")

# The same key in another section is a different option.
print("other section:")
print(set_value(content, "other", "key", "changed"), end="")

# CRLF line endings are kept.
print(repr(set_value("[s]\r\na = 1\r\n", "s", "a", "2")))
