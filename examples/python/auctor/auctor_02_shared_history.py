"""Show one operation history shared by Cicero, Ovid, and Herodotus."""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(root=root, enable_logging=False) as auctor:
        auctor.ovid.write_text("data.txt", "hello")
        print(auctor.cicero.read_text("data.txt"))
        print(auctor.herodotus.exists("data.txt"))
        print([record.component for record in auctor.history.entries()])
