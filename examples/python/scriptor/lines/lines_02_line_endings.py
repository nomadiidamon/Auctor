"""
@example lines_02_line_endings.py
Only CR, LF, and CRLF end a line, and the original text can be rebuilt exactly.
"""

from Auctor.Scriptor.Lines import LineReader


def read_all(reader):
    lines = []
    while (line := reader.read_next_line()) is not None:
        lines.append(line)
    return lines


mixed = "unix\nwindows\r\nold mac\rlast"
lines = read_all(LineReader(mixed))
print("lines:", lines)
print("rebuilt exactly:", "".join(lines) == mixed)

# Form feeds and Unicode separators stay inside a line, unlike str.splitlines().
exotic = "a\x0cb\u2028c\nd"
print("str.splitlines:", exotic.splitlines())
print("LineReader:", read_all(LineReader(exotic)))

# Text that ends with a line break has no trailing empty line.
print("trailing newline:", read_all(LineReader("a\nb\n")))
