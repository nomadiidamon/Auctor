import warnings

import pytest

from Auctor.Carmen.Herodotus import EditReport, OperationOutcome
from Auctor.Carmen.Ovid import Ovid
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


def test_missing_parent_is_a_warning_and_does_not_set_last_failure(work, livy):
    writer = Ovid(work, livy=livy)

    assert writer.write_text("a/f", "x") is False

    assert livy.get_last_failure() is None
    assert "[WARNING] [Carmen.Ovid]" in log_text(livy)
    assert "write_text failed (not_found)" in log_text(livy)


def test_no_match_is_a_warning_and_does_not_set_last_failure(work, livy):
    (work / "f").write_text("abc")
    writer = Ovid(work, livy=livy)

    assert writer.replace_text("f", "zzz", "y") is False

    assert livy.get_last_failure() is None
    assert "[WARNING] [Carmen.Ovid]" in log_text(livy)
    assert "replace_text failed (no_match)" in log_text(livy)


def test_encode_error_is_an_error_and_sets_last_failure(work, livy):
    writer = Ovid(work, livy=livy)

    assert writer.write_text("f", "é", encoding="ascii") is False

    failure = livy.get_last_failure("Carmen.Ovid")
    assert failure.level == "ERROR"
    assert "write_text failed (encoding_error)" in failure.message


def test_already_exists_is_an_error(work, livy):
    (work / "f").write_text("x")
    writer = Ovid(work, livy=livy)

    assert writer.write_text("f", "y", overwrite=False) is False

    assert writer.get_last_operation().outcome is OperationOutcome.ALREADY_EXISTS
    assert "write_text failed (already_exists)" in livy.get_last_failure().message


def test_success_does_not_log(work, livy):
    writer = Ovid(work, livy=livy)

    assert writer.write_text("f", "x") is True
    assert writer.append_text("f", "y") is True
    assert writer.replace_text("f", "x", "z", report=EditReport()) is True

    assert log_text(livy) == ""


def test_without_livy_nothing_is_logged_and_no_warning_is_raised(work, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    writer = Ovid(work)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert writer.write_text("a/f", "x") is False
        assert writer.replace_text("missing", "a", "b") is False

    assert [entry.name for entry in tmp_path.iterdir()] == ["work"]
