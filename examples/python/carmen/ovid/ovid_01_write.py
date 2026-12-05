"""
@example ovid_01_write.py
Write text, bytes, and lines; writes are atomic, and an existing file is never left half-written.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Ovid import Ovid

with tempfile.TemporaryDirectory() as tmp:
    ovid = Ovid(root=tmp)
    cicero = Cicero(root=tmp)

    print("write text:", ovid.write_text("note.txt", "caf\u00e9\r\n"))
    print("write bytes:", ovid.write_bytes("data.bin", b"\x00\x01\x02"))
    print("write lines:", ovid.write_lines("list.txt", ["one", "two"]))

    # Line endings are written exactly as given.
    print("note.txt:", cicero.read_bytes("note.txt"))
    print("list.txt:", repr(cicero.read_text("list.txt")))

    # overwrite=False protects an existing file; the failure is a normal result.
    print("overwrite=False:", ovid.write_text("note.txt", "new", overwrite=False))
    print("unchanged:", repr(cicero.read_text("note.txt")))

    # A missing parent directory is a failure unless create_parents is on.
    print("missing parent:", ovid.write_text("a/b/deep.txt", "x"))
    print("create_parents:", Ovid(root=tmp, create_parents=True).write_text("a/b/deep.txt", "x"))

    # An encode error leaves the original file as it was.
    print("encode error:", ovid.write_text("note.txt", "\u2603", encoding="ascii"))
    print("still intact:", repr(cicero.read_text("note.txt")))

    # Atomic writes leave no temporary files behind.
    print("files:", sorted(p.name for p in Path(tmp).iterdir()))
