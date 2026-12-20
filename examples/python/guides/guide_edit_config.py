"""
@example guide_edit_config.py
Guided example: edit a config while preserving source text.
"""

import tempfile
from pathlib import Path

from Auctor import Auctor

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "settings.ini").write_text(
        "[server]\r\nhost = localhost  ; keep this comment\r\nretries = 3\r\n",
        encoding="utf-8",
        newline="",
    )
    with Auctor(root=root, enable_logging=False) as auctor:
        print("before:", auctor.cicero.read_config_value(
            "settings.ini", "retries", section="server"
        ))
        print("updated:", auctor.ovid.set_config_value(
            "settings.ini", "retries", "5", section="server"
        ))
        print((root / "settings.ini").read_text(encoding="utf-8", newline=""))
