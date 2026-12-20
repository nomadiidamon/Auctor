"""
@example guide_shared_history.py
Guided example: share history and Livy across Carmen components.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(root=root, enable_logging=False) as auctor:
        auctor.herodotus.make_dir("archive")
        auctor.ovid.write_text("archive/data.txt", "saved")
        print("read:", auctor.cicero.read_text("archive/data.txt"))
        print("timeline:", [record.operation for record in auctor.history.entries()])
