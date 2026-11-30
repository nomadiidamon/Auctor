"""
@example config_ini_05_remove.py
Remove one option line; comments, blank lines, and other sections stay put.
"""

from Auctor.Scriptor.Config.INI import remove_entry

content = "# top\n[service]\na=1\n; about b\nb=2\n\n[other]\nb=3\n"

print("remove service.b:")
print(remove_entry(content, "service", "b"), end="")

print("remove the last option of a file with no final newline:")
print(repr(remove_entry("[s]\na = 1\nb = 2", "s", "b")))
