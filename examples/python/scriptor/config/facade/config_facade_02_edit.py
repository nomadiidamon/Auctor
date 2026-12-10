"""
@example config_facade_02_edit.py
Edit any supported format through the same set, add, and remove functions.
"""

from Auctor.Scriptor.Config import add_entry, remove_entry, set_value

json_text = '{\n  "name": "draft"\n}\n'
ini_text = "[service]\nmode = old\n"
env_text = "MODE=old\n"

print("JSON set:", repr(set_value(json_text, "name", "release")))
print("JSON add:", repr(add_entry(json_text, "version", 2)))
print("JSON remove:", repr(remove_entry(json_text, "name")))

print("INI set:", repr(set_value(ini_text, "mode", "new", section="service")))
print("INI add:", repr(add_entry(ini_text, "enabled", "yes", section="service")))
print("INI remove:", repr(remove_entry(ini_text, "mode", section="service")))

print("ENV set:", repr(set_value(env_text, "MODE", "new", format_hint="env")))
print("ENV add:", repr(add_entry(env_text, "ENABLED", "true", format_hint="env")))
print("ENV remove:", repr(remove_entry(env_text, "MODE", format_hint="env")))

# Inputs are never modified.
print("inputs unchanged:", json_text.count("draft") == 1 and "old" in ini_text and "old" in env_text)
