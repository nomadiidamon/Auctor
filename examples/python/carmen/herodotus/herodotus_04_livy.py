"""
@example herodotus_04_livy.py
Inject Livy to see failed operations in the log and as the last failure.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Herodotus import Herodotus
from Auctor.Livy import Livy

with tempfile.TemporaryDirectory() as tmp:
    # Carmen never creates a Livy; the caller owns its lifecycle.
    with Livy("App", path=Path(tmp) / "logs") as livy:
        herodotus = Herodotus(root=tmp, livy=livy)

        # A missing target is a warning, so it does not set the last failure.
        herodotus.remove_file("missing.txt")
        print("after warning:", livy.get_last_failure())

        # Any other expected failure is an error.
        (Path(tmp) / "a.txt").write_text("a", encoding="utf-8")
        (Path(tmp) / "b.txt").write_text("b", encoding="utf-8")
        herodotus.copy("a.txt", "b.txt")

        failure = livy.get_last_failure("Carmen.Herodotus")
        print("last failure:", failure.level, "-", failure.message.split(":")[0])

        # History records both attempts regardless.
        for record in herodotus.get_history():
            print(record.operation, record.outcome.value)

        log_file = livy.log_file

    lines = log_file.read_text(encoding="utf-8").splitlines()
    print("log lines:", len(lines))
