"""
@example guide_diagnose_failure.py
Guided example: connect a failure to history and Livy.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(root=root, log_path=root / "auctor.log") as auctor:
        value = auctor.cicero.read_text("missing.txt")
        record = auctor.history.last()
        print("read:", value)
        print("outcome:", record.outcome.value)
        print("error:", record.error)
