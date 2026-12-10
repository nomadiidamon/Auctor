"""
@example config_env_04_add.py
Append a new assignment, following the document's newline style.
"""

from Auctor.Scriptor.Config.ENV import add_entry

print("LF document:", repr(add_entry("A=1\n", "B", "2")))
print("CRLF document:", repr(add_entry("A=1\r\n", "B", "2")))
print("no final newline gets one first:", repr(add_entry("A=1", "B", "2")))
print("empty document:", repr(add_entry("", "A", "1")))

# Values are written as given, without quoting.
print("value with spaces:", repr(add_entry("", "GREETING", "hello world")))
