"""
@example guide_larger_application.py
Guided example: keep one Auctor object for an application lifecycle.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    auctor = Auctor(
        root=root,
        log_path=root / "auctor.log",
        environment_overrides={"Carmen.Ovid.LOCK": True},
    )
    try:
        if not auctor.start():
            raise RuntimeError(auctor.last_failure.message)
        print("started:", auctor.is_started())
        print("status:", auctor.ovid.write_text("status.txt", "ready"))
    finally:
        auctor.stop()
    print("stopped:", not auctor.is_started())
