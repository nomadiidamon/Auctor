"""
@example config_env_06_workflow.py
Read, edit, and read back, chaining the returned content.
"""

from Auctor.Scriptor.Config.ENV import add_entry, get_value, remove_entry, set_value

content = "MODE=old\n"

print("mode before:", get_value(content, "MODE"))
content = set_value(content, "MODE", "new")
content = add_entry(content, "ENABLED", "true")
content = add_entry(content, "RETRIES", "3")
content = remove_entry(content, "RETRIES")

print("final content:")
print(content, end="")
print("mode after:", get_value(content, "MODE"))
print("enabled:", get_value(content, "ENABLED"))
print("retries removed:", get_value(content, "RETRIES", "<absent>"))
