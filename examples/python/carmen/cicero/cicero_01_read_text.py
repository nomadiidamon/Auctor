"""
@example cicero_01_read_text.py
Read text, bytes, and chunks; an empty file is empty content, not None.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero

with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "note.txt").write_bytes("caf\u00e9\r\nline two\r\n".encode("utf-8"))
    (Path(tmp) / "empty.txt").write_bytes(b"")

    cicero = Cicero(root=tmp)

    # Line endings are preserved, so the text can be edited and written back exactly.
    print("text:", repr(cicero.read_text("note.txt")))
    print("bytes:", cicero.read_bytes("note.txt"))
    print("chunk:", cicero.read_chunk("note.txt", 0, 3))
    print("chunk past the end:", cicero.read_chunk("note.txt", 1000, 3))

    # The caller chooses the encoding; Carmen never guesses.
    print("latin-1:", repr(cicero.read_text("note.txt", encoding="latin-1")))

    # Empty content is "" and is not the same as a failed read (None).
    print("empty file:", repr(cicero.read_text("empty.txt")))
    print("missing file:", cicero.read_text("missing.txt"))
