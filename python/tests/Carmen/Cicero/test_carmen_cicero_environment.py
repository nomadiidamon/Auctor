import pytest

from Auctor.Carmen.Cicero import Cicero, CiceroEnvironmentDefaults
from Auctor.Runtime import Runtime, shutdown_auctor, update_auctor_environment


@pytest.fixture(autouse=True)
def reset_runtime():
    shutdown_auctor()
    yield
    shutdown_auctor()


def test_defaults_are_namespaced():
    defaults = CiceroEnvironmentDefaults()

    assert defaults.namespace == "Carmen.Cicero"
    assert defaults.qualified_values() == {
        "Carmen.Cicero.ENCODING": "utf-8",
        "Carmen.Cicero.ERRORS": "strict",
    }


def test_runtime_aggregates_the_defaults_by_default():
    assert Runtime().get_auctor_environment("Carmen.Cicero") == {
        "ENCODING": "utf-8",
        "ERRORS": "strict",
    }


def test_instance_snapshot_is_taken_at_construction(tmp_path):
    (tmp_path / "f").write_bytes("é".encode("latin-1"))
    update_auctor_environment({"Carmen.Cicero.ENCODING": "latin-1"})
    early = Cicero(tmp_path)
    update_auctor_environment({"Carmen.Cicero.ENCODING": "utf-8"})
    late = Cicero(tmp_path)

    assert early.read_text("f") == "é"
    assert late.read_text("f") is None


def test_errors_setting(tmp_path):
    (tmp_path / "f").write_bytes(b"\xff")
    update_auctor_environment({"Carmen.Cicero.ERRORS": "replace"})

    assert Cicero(tmp_path).read_text("f") == "\ufffd"


def test_constructor_overrides_the_setting(tmp_path):
    (tmp_path / "f").write_bytes("é".encode("utf-8"))
    update_auctor_environment({"Carmen.Cicero.ENCODING": "latin-1"})

    assert Cicero(tmp_path, encoding="utf-8").read_text("f") == "é"


def test_bad_setting_raises_when_the_object_is_created(tmp_path):
    update_auctor_environment({"Carmen.Cicero.ENCODING": "no-such-codec"})

    with pytest.raises(LookupError):
        Cicero(tmp_path)
