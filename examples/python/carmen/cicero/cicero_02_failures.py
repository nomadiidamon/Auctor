"""
@example cicero_02_failures.py
Expected failures return None; the cause is in history and, when injected, in Livy.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero
from Auctor.Livy import Livy

with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "binary.dat").write_bytes(b"\xff\xfe\x00\x01")
    (Path(tmp) / "big.txt").write_text("x" * 100, encoding="utf-8")

    with Livy("App", path=Path(tmp) / "logs") as livy:
        cicero = Cicero(root=tmp, livy=livy)

        print("missing:", cicero.read_text("missing.txt"))
        print("not text:", cicero.read_text("binary.dat"))
        print("too large:", cicero.read_text("big.txt", max_bytes=10))

        # A bad decode policy turns the failure into a result.
        print("replace:", ascii(cicero.read_text("binary.dat", errors="replace")))

        for record in cicero.get_history():
            print(f"{record.operation}: {record.outcome.value}")

        # A missing file is only a warning, so the last failure is the decode error.
        print("last failure:", livy.get_last_failure("Carmen.Cicero").message.split(":")[0])

