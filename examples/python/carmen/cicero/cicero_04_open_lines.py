"""
@example cicero_04_open_lines.py
Open a file as a LineReader; a failed read is None, an empty file is an exhausted reader.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero

with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "log.txt").write_bytes(b"start\r\nwork\r\nstop")
    (Path(tmp) / "empty.txt").write_bytes(b"")

    cicero = Cicero(root=tmp)

    reader = cicero.open_lines("log.txt")
    if reader is not None:
        while (line := reader.read_next_line()) is not None:
            print(f"line {reader.line_number}:", repr(line))

    stripped = cicero.open_lines("log.txt", keepends=False)
    print("peek:", stripped.peek_line())

    print("empty file exhausted:", cicero.open_lines("empty.txt").is_exhausted)
    print("missing file:", cicero.open_lines("missing.txt"))
    print("recorded:", [record.operation for record in cicero.get_history()])
