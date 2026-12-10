"""
@example config_env_05_remove.py
Remove one assignment line and leave everything else, comments included, as it was.
"""

from Auctor.Scriptor.Config.ENV import remove_entry

content = "# header\nA=1\nexport B=2 # note\nC=3\n"

print("remove a plain line:")
print(remove_entry(content, "A"), end="")

print("remove an exported line with a comment:")
print(remove_entry(content, "B"), end="")

print("remove the last line when there is no final newline:")
print(repr(remove_entry("A=1\nB=2", "B")))
