"""
@example config_ini_07_workflow.py
Read, edit, and read back across sections.
"""

from Auctor.Scriptor.Config.INI import add_entry, get_value, remove_entry, set_value

content = "[service]\nmode=old\n"

print("mode before:", get_value(content, "service", "mode"))
content = set_value(content, "service", "mode", "new")
content = add_entry(content, "service", "enabled", "yes")
content = add_entry(content, "logging", "level", "debug")
content = remove_entry(content, "service", "enabled")

print("final content:")
print(content, end="")
print("mode after:", get_value(content, "service", "mode"))
print("level:", get_value(content, "logging", "level"))
print("enabled is gone:", get_value(content, "service", "enabled", "<absent>"))
