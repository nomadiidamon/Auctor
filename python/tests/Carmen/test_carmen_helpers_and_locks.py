import os
import subprocess
import sys
from pathlib import Path

import pytest

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import FileLock, OperationOutcome
from Auctor.Carmen.Ovid import Ovid


def test_lock_timeout_and_release_after_exception(tmp_path):
    sidecar = tmp_path / "shared.lock"
    first = FileLock(sidecar, timeout=1)
    second = FileLock(sidecar, timeout=0)

    assert first.acquire() is True
    assert second.acquire() is False
    try:
        raise RuntimeError("test")
    except RuntimeError:
        first.release()

    assert second.acquire() is True
    second.release()
    assert sidecar.exists()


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


def test_locked_ovid_timeout_records_locked(tmp_path):
    lock = FileLock(tmp_path / "f.txt.lock", timeout=1)
    assert lock.acquire() is True
    try:
        writer = Ovid(tmp_path, lock=True, lock_timeout=0)
        assert writer.append_text("f.txt", "x") is False
        assert writer.get_last_operation().outcome is OperationOutcome.LOCKED
    finally:
        lock.release()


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


def test_parse_and_serialize_failures_are_invalid_content(tmp_path):
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    reader = Cicero(tmp_path)
    writer = Ovid(tmp_path)

    assert reader.read_json("bad.json") is None
    assert reader.get_last_operation().outcome is OperationOutcome.INVALID_CONTENT

    assert writer.write_json("bad-value.json", {1, 2}) is False
    assert writer.get_last_operation().outcome is OperationOutcome.INVALID_CONTENT


def test_config_helpers_preserve_unrelated_text(tmp_path):
    target = tmp_path / "app.ini"
    target.write_text("[server]\r\nhost = old  ; keep\r\ntimeout = 30\r\n", encoding="utf-8", newline="")
    writer = Ovid(tmp_path)
    reader = Cicero(tmp_path)

    assert writer.set_config_value("app.ini", "host", "new", section="server") is True
    assert reader.read_config_value("app.ini", "host", section="server") == "new"
    assert "timeout = 30" in target.read_text(encoding="utf-8")
    assert "old" not in target.read_text(encoding="utf-8")
    assert writer.remove_config_entry("app.ini", "timeout", section="server") is True
    assert "timeout = 30" not in target.read_text(encoding="utf-8")
