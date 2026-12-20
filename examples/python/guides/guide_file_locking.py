"""
@example guide_file_locking.py
Guided example: coordinate appends and edits with advisory locks.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(
        root=root,
        enable_logging=False,
        environment_overrides={
            "Carmen.Ovid.LOCK": True,
            "Carmen.Ovid.LOCK_TIMEOUT": 1.0,
        },
    ) as auctor:
        print("append one:", auctor.ovid.append_text("queue.txt", "one\n"))
        print("append two:", auctor.ovid.append_text("queue.txt", "two\n"))
        print("content:", repr((root / "queue.txt").read_text(encoding="utf-8")))
        print("sidecars:", [path.name for path in root.iterdir() if path.name.endswith(".lock")])
