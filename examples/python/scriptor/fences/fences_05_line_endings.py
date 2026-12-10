"""
@example fences_05_line_endings.py
CRLF documents round-trip, and only CR, LF, or CRLF end a line (not form feeds or U+2028).
"""

from Auctor.Scriptor.Fences import find_fences

crlf = "```text\r\nline one\r\nline two\r\n```\r\n"
(fence,) = find_fences(crlf)
print("newline style:", repr(fence.newline))
print("content:", repr(fence.content))
print("render is identical:", fence.render() == crlf)

exotic = "```text\na\x0cb\u2028c\n```\n"
(fence,) = find_fences(exotic)
print("exotic separators stay inside a line:", repr(fence.content))
print("render is identical:", fence.render() == exotic)

# Blank lines and indentation inside the block are preserved.
spaced = "  ```text\n  first\n\n    indented\n  ```\n"
(fence,) = find_fences(spaced)
print("indent removed, relative spacing kept:", repr(fence.content))
print("render is identical:", fence.render() == spaced)
