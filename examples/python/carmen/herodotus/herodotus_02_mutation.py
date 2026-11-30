"""
@example herodotus_02_mutation.py
Make, copy, move, and remove files and directories.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Herodotus import Herodotus

with tempfile.TemporaryDirectory() as tmp:
    herodotus = Herodotus(root=tmp)
    (Path(tmp) / "a.txt").write_text("hello", encoding="utf-8")

    print("make_dir:", herodotus.make_dir("project/data"))
    print("copy:", herodotus.copy("a.txt", "project/a.txt"))

    # Existing destinations are protected unless overwrite is requested.
    print("copy again:", herodotus.copy("a.txt", "project/a.txt"))
    print("copy overwrite:", herodotus.copy("a.txt", "project/a.txt", overwrite=True))

    print("move:", herodotus.move("project/a.txt", "project/data/b.txt"))
    print("find:", [p.name for p in herodotus.find("project", "*.txt")])

    # remove_file never removes a directory; remove_dir needs recursive for a tree.
    print("remove_file on dir:", herodotus.remove_file("project"))
    print("remove_dir:", herodotus.remove_dir("project"))
    print("remove_dir recursive:", herodotus.remove_dir("project", recursive=True))
    print("exists:", herodotus.exists("project"))
