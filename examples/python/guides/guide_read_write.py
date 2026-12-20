"""
@example guide_read_write.py
Guided example: read and write files safely with Auctor.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(root=root, enable_logging=False) as auctor:
        auctor.ovid.write_text("notes.txt", "first line\n")
        text = auctor.cicero.read_text("notes.txt")
        print("read:", text)
        print("backup:", auctor.ovid.write_text("notes.backup.txt", text or ""))
        print("missing:", auctor.cicero.read_text("missing.txt"))
        print("outcome:", auctor.history.last().outcome.value)
