"""
@example ovid_02_edit.py
Edit in place with replace_text, insert_text, and append_text; learn why an edit did nothing.
"""

import tempfile
from pathlib import Path

from Auctor.Carmen.Herodotus import EditReport
from Auctor.Carmen.Ovid import Ovid

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "notes.txt"
    path.write_bytes(b"red green red\r\nblue\r\n")
    ovid = Ovid(root=tmp)

    report = EditReport()
    print("replace:", ovid.replace_text("notes.txt", "red", "RED", report=report))
    print("  report:", report.outcome.value, report.count)

    print("replace one:", ovid.replace_text("notes.txt", "RED", "red", count=1))
    print("insert:", ovid.insert_text("notes.txt", ">> ", 0))
    print("append:", ovid.append_text("notes.txt", "end\r\n"))
    print("content:", path.read_bytes())

    # No match is False and the file is untouched; the report says why.
    print("no match:", ovid.replace_text("notes.txt", "purple", "x", report=report))
    print("  report:", report.outcome.value, report.count)

    # A file that does not exist is not created by an edit.
    print("missing:", ovid.replace_text("absent.txt", "a", "b", report=report))
    print("  report:", report.outcome.value)

    print("truncate:", ovid.truncate("notes.txt", 3))
    print("content:", path.read_bytes())
