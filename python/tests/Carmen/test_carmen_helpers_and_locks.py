import errno
import os
import subprocess
import sys
from pathlib import Path

import pytest

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import FileLock, Herodotus, OperationOutcome
from Auctor.Carmen.Ovid import Ovid
from Auctor.Livy import Livy


@pytest.fixture
def livy(tmp_path):
    instance = Livy("CarmenHelpers", path=tmp_path / "helpers.log")
    assert instance.initialize()
    yield instance
    instance.shutdown()


def test_lock_timeout_and_context_manager_releases_after_exception(tmp_path):
    sidecar = tmp_path / "shared.lock"
    first = FileLock(sidecar, timeout=1)
    second = FileLock(sidecar, timeout=0)

    with pytest.raises(RuntimeError, match="test"):
        with first as held:
            assert held.acquired and held.locked
            with second as blocked:
                assert not blocked.acquired
            raise RuntimeError("test")

    assert not first.locked
    assert second.acquire() is True
    second.release()
    assert sidecar.exists()


def test_lock_propagates_unexpected_os_error_and_can_be_reused(tmp_path, monkeypatch, livy):
    if sys.platform == "win32":
        import msvcrt as backend
        method = "locking"
    else:
        import fcntl as backend
        method = "flock"

    def fail(*args):
        raise OSError(errno.EIO, "lock I/O error")

    lock = FileLock(tmp_path / "shared.lock", timeout=0)
    with monkeypatch.context() as patch:
        patch.setattr(backend, method, fail)
        with pytest.raises(OSError, match="lock I/O error"):
            lock.acquire()
        writer = Ovid(tmp_path, livy=livy, lock=True, lock_timeout=0)
        assert not writer.append_text("data.txt", "content")
        record = writer.get_last_operation()
        assert record.outcome is OperationOutcome.OTHER_ERROR
        assert "lock I/O error" in record.error
        assert record.error in livy.get_last_failure("Carmen.Ovid").message
    assert lock.acquire()
    lock.release()


def test_ovid_locked_appends_keep_every_update(tmp_path):
    src_dir = Path(__file__).resolve().parents[2] / "src"
    script = tmp_path / "append.py"
    script.write_text(
        "import sys\n"
        "from Auctor.Carmen.Ovid import Ovid\n"
        "writer = Ovid(sys.argv[1], lock=True, lock_timeout=5)\n"
        "assert writer.append_text('shared.txt', sys.argv[2])\n",
        encoding="utf-8",
    )
    processes = [
        subprocess.Popen(
            [sys.executable, str(script), str(tmp_path), str(index)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ, "PYTHONPATH": str(src_dir)},
        )
        for index in range(8)
    ]
    for process in processes:
        _, stderr = process.communicate(timeout=15)
        assert process.returncode == 0, stderr.decode("utf-8", "replace")

    content = (tmp_path / "shared.txt").read_text(encoding="utf-8")
    assert sorted(content) == [str(index) for index in range(8)]


def test_locked_ovid_timeout_records_and_logs_locked(tmp_path, livy):
    lock = FileLock(tmp_path / "f.txt.lock", timeout=1)
    assert lock.acquire() is True
    try:
        writer = Ovid(tmp_path, livy=livy, lock=True, lock_timeout=0)
        assert writer.append_text("f.txt", "x") is False
        assert writer.get_last_operation().outcome is OperationOutcome.LOCKED
        assert "[WARNING] [Carmen.Ovid]" in livy.log_file.read_text(encoding="utf-8")
        assert "append_text failed (locked)" in livy.log_file.read_text(encoding="utf-8")
        assert livy.get_last_failure() is None
    finally:
        lock.release()


def test_locked_herodotus_move_waits_for_destination_lock(tmp_path):
    (tmp_path / "source.txt").write_text("content", encoding="utf-8")
    src_dir = Path(__file__).resolve().parents[2] / "src"
    script = (
        "import sys\n"
        "from Auctor.Carmen.Herodotus import Herodotus\n"
        "hero = Herodotus(sys.argv[1], lock=True)\n"
        "print('ready', flush=True)\n"
        "assert hero.move('source.txt', 'destination.txt')\n"
    )
    lock = FileLock(tmp_path / "destination.txt.lock", timeout=1)
    assert lock.acquire()
    process = subprocess.Popen(
        [sys.executable, "-u", "-c", script, str(tmp_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONPATH": str(src_dir)},
        text=True,
    )
    try:
        assert process.stdout.readline().strip() == "ready"
        with pytest.raises(subprocess.TimeoutExpired):
            process.communicate(timeout=0.25)
    finally:
        lock.release()
        _, stderr = process.communicate(timeout=15)
    assert process.returncode == 0, stderr
    assert (tmp_path / "destination.txt").read_text(encoding="utf-8") == "content"


def test_scriptor_read_and_write_helpers_round_trip(tmp_path):
    writer = Ovid(tmp_path)
    reader = Cicero(tmp_path)

    assert writer.write_json("data.json", {"b": 2, "a": 1}, sort_keys=True) is True
    assert reader.read_json("data.json") == {"a": 1, "b": 2}
    assert reader.read_json("missing.json") is None

    assert writer.write_json_lines("data.jsonl", [{"n": 1}, {"n": 2}]) is True
    assert reader.read_json_lines("data.jsonl") == [{"n": 1}, {"n": 2}]

    assert writer.write_xml("data.xml", {"root": {"value": "hello"}}) is True
    assert reader.read_xml("data.xml")["root"]["value"] == "hello"


@pytest.mark.parametrize(
    ("method", "filename", "args", "valid", "expected", "invalid"),
    [
        ("read_json", "data.json", (), '{"name": "ok"}', {"name": "ok"}, "{"),
        ("read_json_lines", "data.jsonl", (), '{"name": "ok"}\n', [{"name": "ok"}], "{"),
        ("read_yaml", "data.yaml", (), "name: ok\n", {"name": "ok"}, "["),
        ("read_xml", "data.xml", (), "<name>ok</name>", {"name": "ok"}, "<name>"),
        ("read_config_value", "data.json", ("name",), '{"name": "ok"}', "ok", "{"),
    ],
)
def test_read_helpers_report_read_and_parse_failures(
    tmp_path, livy, method, filename, args, valid, expected, invalid
):
    if method == "read_yaml":
        pytest.importorskip("yaml")
    reader = Cicero(tmp_path, livy=livy)
    read = getattr(reader, method)
    target = tmp_path / filename
    target.write_text(valid, encoding="utf-8")
    assert read(filename, *args) == expected
    assert reader.get_last_operation().succeeded

    target.write_text(invalid, encoding="utf-8")
    fallback = []
    assert read(filename, *args, default=fallback) is fallback
    record = reader.get_last_operation()
    assert record.outcome is OperationOutcome.INVALID_CONTENT
    assert record.error
    failure = livy.get_last_failure("Carmen.Cicero")
    assert failure.level == "ERROR"
    assert record.error in failure.message

    target.unlink()
    assert read(filename, *args, default=fallback) is fallback
    assert reader.get_last_operation().outcome is OperationOutcome.NOT_FOUND
    log = livy.log_file.read_text(encoding="utf-8")
    assert f"{method} failed (not_found)" in log
    assert "[WARNING] [Carmen.Cicero]" in log


def test_read_json_null_is_a_success_even_with_a_default(tmp_path):
    (tmp_path / "null.json").write_text("null", encoding="utf-8")
    reader = Cicero(tmp_path)
    assert reader.read_json("null.json", default="fallback") is None
    assert reader.get_last_operation().succeeded
    assert reader.read_json("missing.json") is None
    assert not reader.get_last_operation().succeeded


@pytest.mark.parametrize(
    ("method", "filename", "valid", "invalid"),
    [
        ("write_json", "data.json", {"name": "ok"}, {1, 2}),
        ("write_json_lines", "data.jsonl", [{"name": "ok"}], [{1, 2}]),
        ("write_yaml", "data.yaml", {"name": "ok"}, object()),
        ("write_xml", "data.xml", {"name": "ok"}, {"bad tag": "ok"}),
    ],
)
def test_write_helpers_report_write_and_serialization_failures(
    tmp_path, livy, method, filename, valid, invalid
):
    if method == "write_yaml":
        pytest.importorskip("yaml")
    writer = Ovid(tmp_path, livy=livy)
    write = getattr(writer, method)
    assert write(filename, valid)
    assert writer.get_last_operation().succeeded
    original = (tmp_path / filename).read_bytes()

    assert not write(filename, invalid)
    record = writer.get_last_operation()
    assert record.outcome is OperationOutcome.INVALID_CONTENT
    assert record.error
    failure = livy.get_last_failure("Carmen.Ovid")
    assert failure.level == "ERROR"
    assert record.error in failure.message
    assert (tmp_path / filename).read_bytes() == original

    assert not write(f"missing/{filename}", valid)
    assert writer.get_last_operation().outcome is OperationOutcome.NOT_FOUND
    log = livy.log_file.read_text(encoding="utf-8")
    assert f"{method} failed (not_found)" in log
    assert "[WARNING] [Carmen.Ovid]" in log


@pytest.mark.parametrize(
    ("method", "args"),
    [
        ("set_config_value", ("name", "new")),
        ("add_config_entry", ("added", "new")),
        ("remove_config_entry", ("name",)),
    ],
)
def test_config_edits_report_read_and_parse_failures(tmp_path, livy, method, args):
    writer = Ovid(tmp_path, livy=livy)
    edit = getattr(writer, method)
    target = tmp_path / "settings.json"
    target.write_text("{", encoding="utf-8")
    assert not edit(target.name, *args)
    record = writer.get_last_operation()
    assert record.outcome is OperationOutcome.INVALID_CONTENT
    assert record.error in livy.get_last_failure("Carmen.Ovid").message
    assert target.read_text(encoding="utf-8") == "{"

    target.unlink()
    assert not edit(target.name, *args)
    assert writer.get_last_operation().outcome is OperationOutcome.NOT_FOUND
    assert f"{method} failed (not_found)" in livy.log_file.read_text(encoding="utf-8")


def test_config_helpers_preserve_unrelated_text(tmp_path):
    target = tmp_path / "app.ini"
    target.write_text("[server]\r\nhost = old  ; keep\r\ntimeout = 30\r\n", encoding="utf-8", newline="")
    writer = Ovid(tmp_path)
    reader = Cicero(tmp_path)

    assert writer.set_config_value("app.ini", "host", "new", section="server") is True
    assert reader.read_config_value("app.ini", "host", section="server") == "new"
    assert target.read_bytes() == b"[server]\r\nhost = new  ; keep\r\ntimeout = 30\r\n"
    assert writer.add_config_entry("app.ini", "port", "80", section="server") is True
    assert reader.read_config_value("app.ini", "port", section="server") == "80"
    assert writer.remove_config_entry("app.ini", "timeout", section="server") is True
    assert "timeout = 30" not in target.read_text(encoding="utf-8")


def test_missing_config_key_is_a_logged_no_match(tmp_path, livy):
    target = tmp_path / "settings.json"
    target.write_text('{"name": "ok"}', encoding="utf-8")
    writer = Ovid(tmp_path, livy=livy)
    assert not writer.set_config_value(target.name, "missing", "new")
    assert writer.get_last_operation().outcome is OperationOutcome.NO_MATCH
    assert "set_config_value failed (no_match)" in livy.log_file.read_text(encoding="utf-8")
    assert livy.get_last_failure() is None
    assert target.read_text(encoding="utf-8") == '{"name": "ok"}'


def test_is_within_resolves_paths_without_confining_operations(tmp_path):
    hero = Herodotus(tmp_path)
    assert hero.is_within(tmp_path, "inside/file")
    assert not hero.is_within(tmp_path, "../outside")
