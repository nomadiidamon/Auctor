"""
@example config_ini_03_add_to_section.py
Add an option to an existing section, placing it before the blank lines that separate sections.
"""

from Auctor.Scriptor.Config.INI import add_entry

content = "[service]\na=1\n\n[other]\nb=2\n"

print("add to the first section:")
print(add_entry(content, "service", "c", "3"), end="")

print("add to the last section:")
print(add_entry(content, "other", "c", "3"), end="")

print("no trailing newline in the source:")
print(repr(add_entry("[s]\na=1", "s", "b", "2")))

print("CRLF source:")
print(repr(add_entry("[s]\r\na=1\r\n", "s", "b", "2")))
