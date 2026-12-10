import warnings
from pathlib import Path

import pytest

from Auctor.Carmen.Herodotus import Herodotus, OperationOutcome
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


def test_missing_target_is_a_warning_and_does_not_set_last_failure(work, livy):
    hero = Herodotus(work, livy=livy)

    assert hero.remove_file("nope") is False

    assert livy.get_last_failure() is None
    text = log_text(livy)
    assert "[WARNING] [Carmen.Herodotus]" in text
    assert "remove_file failed (not_found)" in text


def test_other_failures_are_errors_and_set_last_failure(work, livy, monkeypatch):
    hero = Herodotus(work, livy=livy)

    def deny(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "mkdir", deny)

    assert hero.make_dir("d") is False

    failure = livy.get_last_failure()
    assert failure.level == "ERROR"
    assert failure.category == "Carmen.Herodotus"
    assert "make_dir failed (denied)" in failure.message
    assert livy.get_last_failure("Carmen.Herodotus") is failure
    assert "[ERROR] [Carmen.Herodotus]" in log_text(livy)


def test_already_exists_is_an_error(work, livy):
    hero = Herodotus(work, livy=livy)
    (work / "a").touch()
    (work / "b").touch()

    assert hero.copy("a", "b") is False

    assert livy.get_last_failure().level == "ERROR"


def test_success_and_predicates_do_not_log(work, livy):
    hero = Herodotus(work, livy=livy)

    hero.make_dir("d")
    hero.exists("nope")
    hero.is_file("nope")

    assert livy.get_last_failure() is None
    assert log_text(livy) == ""


def test_a_category_can_be_injected_directly(work, livy):
    category = livy.create_category("Custom")
    hero = Herodotus(work, livy=category)

    (work / "f").touch()
    hero.remove_dir("f")

    assert category.get_last_failure() is not None
    assert "[Custom]" in log_text(livy)


def test_history_records_every_attempt_even_when_livy_ignores_it(work, livy):
    hero = Herodotus(work, livy=livy)

    hero.remove_file("nope")

    assert hero.get_last_operation().outcome is OperationOutcome.NOT_FOUND
    assert livy.get_last_failure() is None


def test_without_livy_nothing_is_logged_and_no_warning_is_raised(work, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    hero = Herodotus(work)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert hero.remove_file("nope") is False
        assert hero.make_dir("d") is True

    assert sorted(entry.name for entry in work.iterdir()) == ["d"]
    assert sorted(entry.name for entry in tmp_path.iterdir()) == ["work"]
