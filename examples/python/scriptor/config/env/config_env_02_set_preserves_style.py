"""
@example config_env_02_set_preserves_style.py
Replace a value while keeping the export prefix, spacing, quote style, comment, and newlines.
"""

from Auctor.Scriptor.Config.ENV import set_value

content = "# config\r\nexport TOKEN = 'old value' # retained\r\nOTHER=1\r\n"

updated = set_value(content, "TOKEN", "new value")
print("original:", repr(content))
print("updated: ", repr(updated))

print("unquoted stays unquoted:", repr(set_value("A=1\nB=2\n", "A", "9")))
print("double quotes stay double:", repr(set_value('A="x"\n', "A", "y z")))
print("last line without newline:", repr(set_value("A=1", "A", "2")))
