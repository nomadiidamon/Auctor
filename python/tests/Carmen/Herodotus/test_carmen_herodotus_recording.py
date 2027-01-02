import errno

import pytest

from Auctor.Carmen.Herodotus import OperationHistory, OperationOutcome
from Auctor.Carmen.Herodotus._recording import Done, OperationFailed, Recorder, classify
from Auctor.Livy import Livy


@pytest.mark.parametrize(
    "exc, outcome",
    [
        (FileNotFoundError(), OperationOutcome.NOT_FOUND),
        (FileExistsError(), OperationOutcome.ALREADY_EXISTS),
        (PermissionError(), OperationOutcome.DENIED),
        (IsADirectoryError(), OperationOutcome.WRONG_TYPE),
        (NotADirectoryError(), OperationOutcome.WRONG_TYPE),
        (UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad"), OperationOutcome.ENCODING_ERROR),
        (UnicodeEncodeError("ascii", "é", 0, 1, "bad"), OperationOutcome.ENCODING_ERROR),
        (OSError(errno.ENAMETOOLONG, "name too long"), OperationOutcome.NAME_TOO_LONG),
        (OSError(errno.ELOOP, "too many levels of symbolic links"), OperationOutcome.SYMLINK_LOOP),
        (OSError("other"), OperationOutcome.OTHER_ERROR),
    ],
)
def test_classify_maps_exceptions_to_outcomes(exc, outcome):
    assert classify(exc) is outcome


def test_run_returns_the_value_and_records_success_with_count():
    recorder = Recorder("Test", OperationHistory(10), None)

    assert recorder.run("op", "p", lambda: Done("value", 3), None) == "value"

    record = recorder.history.last()
    assert record.succeeded and record.count == 3 and record.error is None


@pytest.mark.parametrize("outcome", [OperationOutcome.NO_MATCH, OperationOutcome.TOO_LARGE])
def test_operation_failed_carries_its_outcome(outcome):
    recorder = Recorder("Test", OperationHistory(10), None)

    def action():
        raise OperationFailed(outcome, "why")

    assert recorder.run("op", "p", action, False) is False

    record = recorder.history.last()
    assert record.outcome is outcome and record.error == "why"


def test_unexpected_exceptions_propagate_and_are_not_recorded():
    recorder = Recorder("Test", OperationHistory(10), None)

    def action():
        raise RuntimeError("bug")

    with pytest.raises(RuntimeError):
        recorder.run("op", "p", action, False)

    assert len(recorder.history) == 0


def test_no_match_is_logged_as_a_warning(tmp_path):
    livy = Livy("RecordingTest", path=tmp_path / "logs")
    livy.initialize()
    try:
        recorder = Recorder("Test", OperationHistory(10), livy)

        def action():
            raise OperationFailed(OperationOutcome.NO_MATCH, "nothing to replace")

        recorder.run("replace_text", "p", action, False)

        assert livy.get_last_failure() is None
        assert "[WARNING] [Carmen.Test]" in livy.log_file.read_text(encoding="utf-8")
    finally:
        livy.shutdown()
