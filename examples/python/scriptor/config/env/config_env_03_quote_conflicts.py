"""
@example config_env_03_quote_conflicts.py
A quoted value cannot hold its own quote character, so the edit is refused instead of corrupting the line.
"""

from Auctor.Scriptor.Config.ENV import set_value

print("apostrophe inside double quotes:", set_value('NOTE="old"\n', "NOTE", "it's fine").strip())

try:
    set_value("NOTE='old'\n", "NOTE", "it's broken")
except ValueError as error:
    print("apostrophe inside single quotes: ValueError -", error)

try:
    set_value('NOTE="old"\n', "NOTE", 'say "hi"')
except ValueError as error:
    print("double quote inside double quotes: ValueError -", error)

# Unquoted values have no quote to conflict with.
print("unquoted:", set_value("NOTE=old\n", "NOTE", "it's fine").strip())
