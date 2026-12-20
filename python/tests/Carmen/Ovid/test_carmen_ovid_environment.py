import pytest

from Auctor.Carmen.Ovid import Ovid, OvidEnvironmentDefaults
from Auctor.Runtime import Runtime, shutdown_auctor, update_auctor_environment


@pytest.fixture(autouse=True)
def reset_runtime():
    shutdown_auctor()
    yield
    shutdown_auctor()


def test_defaults_are_namespaced():
    defaults = OvidEnvironmentDefaults()

    assert defaults.namespace == "Carmen.Ovid"
    assert defaults.qualified_values() == {
        "Carmen.Ovid.ENCODING": "utf-8",
        "Carmen.Ovid.ERRORS": "strict",
        "Carmen.Ovid.ATOMIC": True,
        "Carmen.Ovid.CREATE_PARENTS": False,
        "Carmen.Ovid.LOCK": False,
        "Carmen.Ovid.LOCK_TIMEOUT": 5.0,
    }


def test_runtime_aggregates_the_defaults_by_default():
    assert Runtime().get_auctor_environment("Carmen.Ovid") == {
        "ENCODING": "utf-8",
        "ERRORS": "strict",
        "ATOMIC": True,
        "CREATE_PARENTS": False,
        "LOCK": False,
        "LOCK_TIMEOUT": 5.0,
    }


def test_instance_snapshot_is_taken_at_construction(tmp_path):
    update_auctor_environment({"Carmen.Ovid.ENCODING": "latin-1"})
    early = Ovid(tmp_path)
    update_auctor_environment({"Carmen.Ovid.ENCODING": "utf-8"})
    late = Ovid(tmp_path)

    early.write_text("early", "é")
    late.write_text("late", "é")

    assert (tmp_path / "early").read_bytes() == b"\xe9"
    assert (tmp_path / "late").read_bytes() == "é".encode("utf-8")


def test_errors_setting(tmp_path):
    update_auctor_environment({"Carmen.Ovid.ENCODING": "ascii", "Carmen.Ovid.ERRORS": "replace"})

    assert Ovid(tmp_path).write_text("f", "é") is True
    assert (tmp_path / "f").read_bytes() == b"?"


def test_atomic_setting(tmp_path, monkeypatch):
    import os

    update_auctor_environment({"Carmen.Ovid.ATOMIC": False})
    monkeypatch.setattr(os, "replace", lambda *a, **k: pytest.fail("must not replace"))

    assert Ovid(tmp_path).write_text("f", "x") is True


def test_create_parents_setting(tmp_path):
    assert Ovid(tmp_path).write_text("a/f", "x") is False
    update_auctor_environment({"Carmen.Ovid.CREATE_PARENTS": True})

    assert Ovid(tmp_path).write_text("a/f", "x") is True


def test_constructor_overrides_the_settings(tmp_path):
    update_auctor_environment(
        {"Carmen.Ovid.ENCODING": "latin-1", "Carmen.Ovid.CREATE_PARENTS": True}
    )
    writer = Ovid(tmp_path, encoding="utf-8", create_parents=False)

    assert writer.write_text("a/f", "x") is False
    assert writer.write_text("g", "é") is True
    assert (tmp_path / "g").read_bytes() == "é".encode("utf-8")


def test_bad_settings_raise_when_the_object_is_created(tmp_path):
    update_auctor_environment({"Carmen.Ovid.ENCODING": "no-such-codec"})
    with pytest.raises(LookupError):
        Ovid(tmp_path)

    shutdown_auctor()
    update_auctor_environment({"Carmen.Ovid.ATOMIC": "yes"})
    with pytest.raises(TypeError):
        Ovid(tmp_path)
