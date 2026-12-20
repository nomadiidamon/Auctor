import pytest

from Auctor.Carmen.Herodotus import Herodotus, HerodotusEnvironmentDefaults, OperationHistory
from Auctor.Runtime import Runtime, shutdown_auctor, update_auctor_environment


@pytest.fixture(autouse=True)
def reset_runtime():
    shutdown_auctor()
    yield
    shutdown_auctor()


def test_defaults_are_namespaced():
    defaults = HerodotusEnvironmentDefaults()

    assert defaults.namespace == "Carmen.Herodotus"
    assert defaults.qualified_values() == {
        "Carmen.Herodotus.MAX_HISTORY": 1000,
        "Carmen.Herodotus.LOCK": False,
    }


def test_runtime_aggregates_the_defaults_by_default():
    values = Runtime().get_auctor_environment("Carmen.Herodotus")

    assert values == {"MAX_HISTORY": 1000, "LOCK": False}


def test_history_reads_the_runtime_setting_when_created():
    update_auctor_environment({"Carmen.Herodotus.MAX_HISTORY": 2})

    history = OperationHistory()

    assert history.max_records == 2


def test_instance_snapshot_is_taken_at_construction(tmp_path):
    update_auctor_environment({"Carmen.Herodotus.MAX_HISTORY": 2})
    early = Herodotus(tmp_path)
    update_auctor_environment({"Carmen.Herodotus.MAX_HISTORY": 3})
    late = Herodotus(tmp_path)

    for _ in range(5):
        early.exists("a")
        late.exists("a")

    assert len(early.history) == 2
    assert len(late.history) == 3


def test_constructor_history_overrides_the_setting(tmp_path):
    update_auctor_environment({"Carmen.Herodotus.MAX_HISTORY": 2})
    hero = Herodotus(tmp_path, history=OperationHistory(4))

    for _ in range(6):
        hero.exists("a")

    assert len(hero.history) == 4


def test_zero_setting_disables_recording(tmp_path):
    update_auctor_environment({"Carmen.Herodotus.MAX_HISTORY": 0})
    hero = Herodotus(tmp_path)

    assert hero.exists(".") is True
    assert hero.get_history() == ()
