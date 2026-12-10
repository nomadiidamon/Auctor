"""
@example herodotus_01_discovery.py
Check, list, find, and stat filesystem entries.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Herodotus import Herodotus

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    (base / "src").mkdir()
    (base / "src" / "main.py").write_text("print('hi')\n", encoding="utf-8")
    (base / "src" / "util.py").write_text("", encoding="utf-8")
    (base / "notes.txt").write_text("notes", encoding="utf-8")

    # root is path context: relative paths are resolved against it.
    herodotus = Herodotus(root=base)

    # Predicates answer True or False; False is a normal answer, not a failure.
    print("exists:", herodotus.exists("src"), herodotus.exists("missing"))
    print("is_file:", herodotus.is_file("notes.txt"), herodotus.is_dir("notes.txt"))

    # Discovery returns sorted lists, and an empty list on failure.
    print("list_dir:", [p.name for p in herodotus.list_dir(".")])
    print("find:", [p.name for p in herodotus.find(".", "*.py")])
    print("missing:", herodotus.list_dir("missing"))

    info = herodotus.stat("notes.txt")
    print("stat:", info.size, info.is_file)
    print("stat missing:", herodotus.stat("missing"))
