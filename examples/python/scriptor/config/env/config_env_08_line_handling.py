"""
@example config_env_08_line_handling.py
Only a line feed ends a line, and only well-formed assignment lines count as entries.
"""

from Auctor.Scriptor.Config.ENV import get_value, remove_entry

# A form feed is not a line break here, so B is not a separate entry.
content = "A=1\x0cB=2\n"
print("A holds the form feed:", repr(get_value(content, "A")))
print("B is not an entry:", get_value(content, "B", "<absent>"))

# Lines that are not assignments are skipped, not treated as errors.
mixed = "just words\n# comment\nA=1\n=broken\n"
print("A found among other lines:", get_value(mixed, "A"))
print("after removing A:", repr(remove_entry(mixed, "A")))

# When a key appears twice, the first assignment is the one read and removed.
twice = "A=first\nA=second\n"
print("first duplicate wins:", get_value(twice, "A"))
print("remove drops the first:", repr(remove_entry(twice, "A")))
