"""
@example ovid_03_config_roundtrip.py
Cicero reads, Scriptor.Config edits in memory, Ovid writes; unrelated text is preserved.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Ovid import Ovid
from Auctor.Scriptor.Config.JSON import get_value, set_value

with tempfile.TemporaryDirectory() as tmp:
    original = '{\n  "name": "Auctor",   "retries": 3,\n  "debug": false\n}\n'
    (Path(tmp) / "settings.json").write_text(original, encoding="utf-8", newline="")

    cicero = Cicero(root=tmp)
    ovid = Ovid(root=tmp)

    text = cicero.read_text("settings.json")
    if text is None:
        raise SystemExit("could not read settings.json")

    edited = set_value(text, "retries", 5)
    if not ovid.write_text("settings.json", edited):
        raise SystemExit("could not write settings.json")

    # Convenience wrapper: preserve text, update one key, and use the same atomic write.
    if not ovid.set_config_value("settings.json", "retries", 5):
        raise SystemExit("could not update settings.json with the helper")

    result = cicero.read_text("settings.json")
    print("retries:", get_value(result, "retries"))
    print("only the value changed:", result == original.replace('"retries": 3', '"retries": 5'))
    print(result, end="")
