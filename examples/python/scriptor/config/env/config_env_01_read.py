"""
@example config_env_01_read.py
Read assignment values: export prefixes, quotes, and trailing comments are understood.
"""

from Auctor.Scriptor.Config.ENV import get_value

content = """\
# service settings
HOST=localhost
export TOKEN = 'old value' # retained
NAME="quoted name"
EMPTY=
MIXED="not closed'
#COMMENTED=ignored
"""

print("plain:", get_value(content, "HOST"))
print("export, spaces, quotes, comment:", get_value(content, "TOKEN"))
print("double quotes:", get_value(content, "NAME"))
print("empty value:", repr(get_value(content, "EMPTY")))
print("mismatched quotes are kept:", get_value(content, "MIXED"))
print("commented-out key:", get_value(content, "COMMENTED", "<absent>"))
print("missing key:", get_value(content, "MISSING", "fallback"))
