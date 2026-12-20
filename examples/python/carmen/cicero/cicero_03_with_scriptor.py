"""
@example cicero_03_with_scriptor.py
Cicero reads text; Scriptor interprets it in memory. Carmen does not parse.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero
from Auctor.Scriptor.Config.JSON import get_value
from Auctor.Scriptor.Lines import LineReader

with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "settings.json").write_text('{\n  "name": "Auctor",\n  "retries": 3\n}\n', encoding="utf-8")

    cicero = Cicero(root=tmp)

    text = cicero.read_text("settings.json")
    if text is None:
        raise SystemExit("could not read settings.json")

    print("name:", get_value(text, "name"))
    print("retries:", get_value(text, "retries"))

    # Convenience wrapper: the same read-and-parse flow in one call.
    print("helper name:", cicero.read_json("settings.json")["name"])

    reader = LineReader(text)
    while (line := reader.read_next_line()) is not None:
        print(f"line {reader.line_number}:", repr(line))
