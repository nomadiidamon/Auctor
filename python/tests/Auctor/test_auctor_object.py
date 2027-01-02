import pytest

import Auctor as auctor_package
from Auctor import (
    Auctor,
    Category,
    EditReport,
    Failure,
    OperationHistory,
    OperationOutcome,
    OperationRecord,
    shutdown_all,
)
from Auctor.Livy import Livy
from Auctor.Runtime import runtime as runtime_module


def test_top_level_diagnostic_types_are_exported():
    assert auctor_package.Category is Category
    assert auctor_package.EditReport is EditReport
    assert auctor_package.Failure is Failure
    assert auctor_package.OperationHistory is OperationHistory
    assert auctor_package.OperationOutcome is OperationOutcome
    assert auctor_package.OperationRecord is OperationRecord
    assert auctor_package.shutdown_all is shutdown_all


def test_exported_object_lifecycle_is_repeatable(tmp_path):
    auctor = Auctor(root=tmp_path, log_path=tmp_path / "auctor.log")

    assert auctor.start() is True
    assert auctor.is_started() is True
    assert auctor.start() is True
    auctor.stop()
    auctor.stop()

    assert auctor.is_started() is False
    assert auctor.livy.is_initialized() is False


def test_context_manager_stops_created_livy_on_exception(tmp_path):
    auctor = Auctor(root=tmp_path, log_path=tmp_path / "auctor.log")

    with pytest.raises(RuntimeError):
        with auctor as active:
            assert active is auctor
            raise RuntimeError("boom")

    assert auctor.is_started() is False
    assert auctor.livy.is_initialized() is False


def test_injected_livy_and_history_are_reused(tmp_path):
    livy = Livy("Injected", tmp_path / "injected.log")
    history = OperationHistory(25)
    auctor = Auctor(
        root=tmp_path,
        livy=livy,
        history=history,
        log_path=tmp_path / "ignored.log",
    )

    assert auctor.start() is True
    assert auctor.livy is livy
    assert auctor.history is history

    auctor.stop()
    assert livy.is_initialized() is True

    livy.shutdown()


def test_injected_livy_logging_state_is_not_modified(tmp_path):
    livy = Livy("Shared", tmp_path / "shared.log")
    first = Auctor(root=tmp_path, livy=livy)
    assert first.start() is True

    second = Auctor(root=tmp_path, livy=livy, enable_logging=False)
    assert second.start() is True

    assert livy.logging_enabled is True
    assert livy.is_initialized() is True
    livy.shutdown()


def test_components_share_history(tmp_path):
    auctor = Auctor(root=tmp_path, enable_logging=False)
    (tmp_path / "input.txt").write_text("hello", encoding="utf-8")

    assert auctor.cicero.read_text("input.txt") == "hello"
    assert auctor.ovid.write_text("output.txt", "world") is True
    assert auctor.herodotus.exists("output.txt") is True

    assert len(auctor.history) == 3
    assert {record.component for record in auctor.history.entries()} == {
        "Cicero",
        "Ovid",
        "Herodotus",
    }


def test_objects_keep_environment_overrides_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_module, "_runtime", runtime_module.Runtime())
    runtime_module.initialize_auctor({"Carmen.Cicero.ENCODING": "latin-1"})
    global_environment = dict(runtime_module.get_auctor_environment())
    assert global_environment["Carmen.Cicero.ENCODING"] == "latin-1"

    first = Auctor(
        root=tmp_path,
        enable_logging=False,
        environment_overrides={
            "Carmen.Cicero.ENCODING": "utf-8",
        },
    )
    assert first.cicero._encoding == "utf-8"
    assert dict(runtime_module.get_auctor_environment()) == global_environment

    second = Auctor(
        root=tmp_path,
        enable_logging=False,
        environment_overrides={
            "Carmen.Cicero.ENCODING": "ascii",
        },
    )

    assert first.cicero._encoding == "utf-8"
    assert second.cicero._encoding == "ascii"
    assert dict(runtime_module.get_auctor_environment()) == global_environment


def test_enable_logging_false_creates_no_log_file(tmp_path):
    log_path = tmp_path / "disabled.log"
    auctor = Auctor(root=tmp_path, log_path=log_path, enable_logging=False)

    assert auctor.start() is True
    auctor.livy.info("this must stay silent")

    assert not log_path.exists()
    auctor.stop()


def test_object_exposes_last_failure_and_log_file(tmp_path):
    auctor = Auctor(root=tmp_path, log_path=tmp_path / "auctor.log")

    assert auctor.last_failure is None
    assert auctor.log_file is None
    assert auctor.start() is True
    assert auctor.log_file == tmp_path / "auctor.log"

    auctor.livy.error("test failure")
    assert isinstance(auctor.last_failure, Failure)
    assert auctor.last_failure.message == "test failure"

    auctor.stop()


def test_start_reports_initialization_failure(tmp_path, monkeypatch):
    livy = Livy("InjectedFailure", tmp_path / "unused.log")

    def fail_initialize(path=None):
        livy._record_failure("ERROR", "Livy initialization failed: denied", None, None)
        return False

    monkeypatch.setattr(livy, "initialize", fail_initialize)
    auctor = Auctor(root=tmp_path, livy=livy)

    assert auctor.start() is False
    assert auctor.is_started() is False
    assert auctor.last_failure.message == "Livy initialization failed: denied"

    auctor.stop()


def test_bad_constructor_arguments_raise(tmp_path):
    with pytest.raises(TypeError):
        Auctor(root=object())
    with pytest.raises(ValueError):
        Auctor(root="")
    with pytest.raises(ValueError):
        Auctor(name="")
    with pytest.raises(TypeError):
        Auctor(enable_logging="yes")
    with pytest.raises(TypeError):
        Auctor(log_path=object())
