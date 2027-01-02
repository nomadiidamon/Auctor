"""
@example lines_03_peek_and_reset.py
Look ahead with peek_line, drop line endings with keepends=False, and read again after reset.
"""

from Auctor.Scriptor.Lines import LineReader

reader = LineReader("[server]\r\nhost=localhost\r\nport=8080\r\n", keepends=False)

# Peek to decide what to do without consuming the line.
while (upcoming := reader.peek_line()) is not None:
    if upcoming.startswith("["):
        print(f"line {reader.line_number + 1} starts a section:", upcoming)
    reader.read_next_line()

print("lines read:", reader.line_number)
print("exhausted:", reader.is_exhausted)

reader.reset()
print("after reset:", reader.line_number, reader.is_exhausted)
print("first line again:", repr(reader.read_next_line()))
