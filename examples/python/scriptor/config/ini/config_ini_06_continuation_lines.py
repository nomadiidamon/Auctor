"""
@example config_ini_06_continuation_lines.py
A value can continue on more indented lines; edits treat the whole value as one unit.
"""

from Auctor.Scriptor.Config.INI import get_value, remove_entry, set_value

content = "[s]\na = 1\n  more of a\nc = 3\n"

print("a reads as multiple lines:", repr(get_value(content, "s", "a")))
print("continuation text is not an option:", get_value("[s]\na = 1\n  b = 2\n", "s", "b", "<absent>"))

print("set replaces the whole value:")
print(set_value(content, "s", "a", "9"), end="")

print("remove takes the continuation too:")
print(remove_entry(content, "s", "a"), end="")
