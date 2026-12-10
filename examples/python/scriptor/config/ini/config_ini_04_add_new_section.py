"""
@example config_ini_04_add_new_section.py
Adding to a section that does not exist appends the section at the end.
"""

from Auctor.Scriptor.Config.INI import add_entry

content = "[service]\na=1\n"

print("new section appended:")
print(add_entry(content, "extras", "key", "value"), end="")

print("into empty content:")
print(add_entry("", "first", "key", "value"), end="")

print("into content with no final newline:")
print(repr(add_entry("[s]\na=1", "t", "b", "2")))
