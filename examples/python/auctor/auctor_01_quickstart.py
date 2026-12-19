"""A small Auctor quickstart with ready-wired file, history, and log components."""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    with Auctor(root=root, log_path=root / "auctor.log") as auctor:
        auctor.ovid.write_text("config.json", '{"ready": true}')
        text = auctor.cicero.read_text("config.json")
        auctor.livy.info("quickstart complete")

        print(text)
        print(auctor.history.last().operation)
        print(auctor.log_file.name)
