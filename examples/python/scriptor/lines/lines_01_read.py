"""
@example lines_01_read.py
Read text one line at a time; the end of the text is None, not an error.
"""

from Auctor.Scriptor.Lines import LineReader

reader = LineReader("alpha\nbeta\n\ngamma")
print("exhausted at start:", reader.is_exhausted)

while (line := reader.read_next_line()) is not None:
    print(f"line {reader.line_number}:", repr(line))

print("exhausted at end:", reader.is_exhausted)
print("next read:", reader.read_next_line())

# An empty line is "\n", which is different from None.
empty = LineReader("")
print("empty text exhausted:", empty.is_exhausted)
print("empty text next line:", empty.read_next_line())
