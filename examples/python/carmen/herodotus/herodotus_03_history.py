"""
@example herodotus_03_history.py
Inspect and filter the history of operations.
"""

import tempfile

from Auctor.Carmen.Herodotus import Herodotus, OperationHistory, OperationOutcome

with tempfile.TemporaryDirectory() as tmp:
    # A history can be shared by passing the same object to several instances.
    history = OperationHistory(max_records=100)
    herodotus = Herodotus(root=tmp, history=history)

    herodotus.make_dir("data")
    herodotus.copy("missing.txt", "data/copy.txt")
    herodotus.make_dir("data", exist_ok=False)
    herodotus.exists("data")

    for record in history.entries():
        print(record.sequence, record.operation, record.outcome.value)

    print("failures:", [r.operation for r in history.failures()])
    print("make_dir:", len(history.filter(operation="make_dir")))

    # The outcome says why an operation ended as it did.
    last_failure = history.failures()[-1]
    print(last_failure.outcome is OperationOutcome.ALREADY_EXISTS)
    print(sorted(last_failure.to_dict()))

    herodotus.clear_history()
    print("after clear:", len(history))
