"""
@example ovid_04_history.py
One shared history across Herodotus, Cicero, and Ovid, printed as a timeline.
"""

import tempfile

from Auctor.Carmen import Cicero, Herodotus, Ovid, OperationHistory

with tempfile.TemporaryDirectory() as tmp:
    history = OperationHistory()
    herodotus = Herodotus(root=tmp, history=history)
    cicero = Cicero(root=tmp, history=history)
    ovid = Ovid(root=tmp, history=history)

    herodotus.make_dir("data")
    ovid.write_text("data/log.txt", "start\n")
    ovid.append_text("data/log.txt", "more\n")
    cicero.read_text("data/log.txt")
    ovid.replace_text("data/log.txt", "missing", "x")
    herodotus.copy("data/log.txt", "data/copy.txt")

    for record in history.entries():
        print(f"{record.sequence} {record.component}.{record.operation}: {record.outcome.value}")

    print("failures:", [record.operation for record in history.failures()])
    print("Ovid only:", len([r for r in history.entries() if r.component == "Ovid"]))
