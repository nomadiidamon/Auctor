import dataclasses
import threading

import pytest

from Auctor.Carmen.Herodotus import OperationHistory, OperationOutcome, OperationRecord


def add(history, operation="read_text", path="a.txt", outcome=OperationOutcome.SUCCEEDED, **kwargs):
    return history.record(operation, "Test", path, outcome, **kwargs)


def test_records_are_numbered_from_one_and_ordered_oldest_first():
    history = OperationHistory(10)
    first, second = add(history, path="a"), add(history, path="b")

    assert (first.sequence, second.sequence) == (1, 2)
    assert history.entries() == (first, second)
    assert history.last() is second
    assert len(history) == 2


def test_empty_history_has_no_last_record():
    assert OperationHistory(10).last() is None


def test_bounded_retention_evicts_oldest_first():
    history = OperationHistory(3)
    for index in range(5):
        add(history, path=str(index))

    assert [entry.path for entry in history.entries()] == ["2", "3", "4"]
    assert [entry.sequence for entry in history.entries()] == [3, 4, 5]


def test_zero_max_records_disables_recording():
    history = OperationHistory(0)

    record = add(history)

    assert record.sequence == 1
    assert len(history) == 0
    assert history.last() is None


def test_max_records_defaults_to_the_runtime_setting():
    assert OperationHistory().max_records == 1000


@pytest.mark.parametrize("bad", ["3", 1.5, True])
def test_max_records_wrong_type_raises_type_error(bad):
    with pytest.raises(TypeError):
        OperationHistory(bad)


def test_negative_max_records_raises_value_error():
    with pytest.raises(ValueError):
        OperationHistory(-1)


def test_succeeded_follows_the_outcome():
    history = OperationHistory(10)

    assert add(history).succeeded is True
    assert add(history, outcome=OperationOutcome.NOT_FOUND).succeeded is False
    assert add(history, outcome=OperationOutcome.NO_MATCH).succeeded is False


def test_failures_returns_only_failed_records():
    history = OperationHistory(10)
    add(history)
    failed = add(history, outcome=OperationOutcome.DENIED, error="PermissionError: no")

    assert history.failures() == (failed,)


def test_filter_by_operation_path_and_succeeded():
    history = OperationHistory(10)
    read_a = add(history, "read_text", "a.txt")
    read_b = add(history, "read_text", "b.txt", OperationOutcome.NOT_FOUND)
    write_a = add(history, "write_text", "a.txt")

    assert history.filter() == (read_a, read_b, write_a)
    assert history.filter(operation="read_text") == (read_a, read_b)
    assert history.filter(path="a.txt") == (read_a, write_a)
    assert history.filter(succeeded=False) == (read_b,)
    assert history.filter(operation="read_text", path="a.txt", succeeded=True) == (read_a,)
    assert history.filter(operation="missing") == ()


def test_clear_drops_records_but_sequence_keeps_increasing():
    history = OperationHistory(10)
    add(history)
    history.clear()

    assert len(history) == 0
    assert add(history).sequence == 2


def test_entries_is_a_snapshot():
    history = OperationHistory(10)
    add(history)
    snapshot = history.entries()
    add(history)

    assert len(snapshot) == 1


def test_record_stores_target_count_and_error_but_not_content():
    history = OperationHistory(10)

    record = add(history, "move", "a", target="b", count=2, error="boom")

    assert (record.target, record.count, record.error) == ("b", 2, "boom")
    assert {field.name for field in dataclasses.fields(OperationRecord)} == {
        "sequence",
        "operation",
        "component",
        "path",
        "target",
        "succeeded",
        "outcome",
        "count",
        "error",
        "timestamp",
    }


def test_record_is_frozen():
    record = add(OperationHistory(10))

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.path = "other"


def test_to_dict_is_plain_and_matches_the_record():
    record = add(OperationHistory(10), "copy", "a", OperationOutcome.ALREADY_EXISTS, target="b")

    data = record.to_dict()

    assert data["outcome"] == "already_exists"
    assert data["succeeded"] is False
    assert data["target"] == "b"
    assert data["sequence"] == record.sequence
    assert all(not isinstance(value, OperationOutcome) for value in data.values())


def test_concurrent_recording_loses_nothing_and_keeps_sequences_unique():
    history = OperationHistory(10_000)

    def work():
        for _ in range(200):
            add(history)

    threads = [threading.Thread(target=work) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    sequences = [entry.sequence for entry in history.entries()]
    assert sequences == list(range(1, 1601))
