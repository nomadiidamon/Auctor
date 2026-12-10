import warnings

import pytest

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import OperationOutcome
from Auctor.Livy import Livy


@pytest.fixture
def livy(tmp_path):
    instance = Livy("CarmenTest", path=tmp_path / "logs")
    instance.initialize()
    yield instance
    instance.shutdown()


@pytest.fixture
def work(tmp_path):
    directory = tmp_path / "work"
    directory.mkdir()
    return directory


def log_text(livy):
    return livy.log_file.read_text(encoding="utf-8")


def test_missing_file_is_a_warning_and_does_not_set_last_failure(work, livy):
    reader = Cicero(work, livy=livy)

    assert reader.read_text("nope") is None

    assert livy.get_last_failure() is None
    assert "[WARNING] [Carmen.Cicero]" in log_text(livy)
    assert "read_text failed (not_found)" in log_text(livy)


def test_decode_error_is_an_error_and_sets_last_failure(work, livy):
    (work / "f").write_bytes(b"\xff")
    reader = Cicero(work, livy=livy)

    assert reader.read_text("f") is None

    failure = livy.get_last_failure("Carmen.Cicero")
    assert failure.level == "ERROR"
    assert "read_text failed (encoding_error)" in failure.message


def test_too_large_is_an_error(work, livy):
    (work / "f").write_bytes(b"abc")
    reader = Cicero(work, livy=livy)

    assert reader.read_bytes("f", max_bytes=1) is None

    assert reader.get_last_operation().outcome is OperationOutcome.TOO_LARGE
    assert "read_bytes failed (too_large)" in livy.get_last_failure().message


def test_success_does_not_log(work, livy):
    (work / "f").write_text("x")
    reader = Cicero(work, livy=livy)

    assert reader.read_text("f") == "x"

    assert log_text(livy) == ""


def test_without_livy_nothing_is_logged_and_no_warning_is_raised(work, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reader = Cicero(work)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert reader.read_text("nope") is None

    assert [entry.name for entry in tmp_path.iterdir()] == ["work"]
