import os
import stat
import sys

import pytest

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import EditReport, Herodotus, OperationHistory, OperationOutcome
from Auctor.Carmen.Ovid import Ovid
from Auctor.Scriptor.Config.JSON import get_value, set_value

not_root = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores permission bits")
posix_only = pytest.mark.skipif(sys.platform == "win32", reason="POSIX behavior")


@pytest.fixture
def ovid(tmp_path):
    return Ovid(tmp_path)


def last(ovid):
    return ovid.get_last_operation()


def leftovers(directory):
    return sorted(entry.name for entry in directory.iterdir())


# Round trips


def test_text_round_trip_through_cicero(tmp_path, ovid):
    assert ovid.write_text("f.txt", "héllo ☃") is True

    assert Cicero(tmp_path).read_text("f.txt") == "héllo ☃"
    assert (tmp_path / "f.txt").read_bytes() == "héllo ☃".encode("utf-8")
    assert last(ovid).outcome is OperationOutcome.SUCCEEDED


def test_bytes_round_trip(tmp_path, ovid):
    data = bytes(range(256))

    assert ovid.write_bytes("f.bin", data) is True
    assert ovid.write_bytes("g.bin", bytearray(b"ab")) is True
    assert ovid.write_bytes("h.bin", memoryview(b"cd")) is True

    assert (tmp_path / "f.bin").read_bytes() == data
    assert (tmp_path / "g.bin").read_bytes() == b"ab"
    assert (tmp_path / "h.bin").read_bytes() == b"cd"


def test_empty_content_creates_an_empty_file(tmp_path, ovid):
    assert ovid.write_text("e.txt", "") is True
    assert ovid.write_bytes("e.bin", b"") is True

    assert (tmp_path / "e.txt").read_bytes() == b""
    assert Cicero(tmp_path).read_bytes("e.bin") == b""


def test_name_too_long_is_a_clear_outcome(tmp_path, ovid):
    assert ovid.write_text("x" * 300, "data") is False
    assert last(ovid).outcome is OperationOutcome.NAME_TOO_LONG


@pytest.mark.parametrize(
    "method,args",
    [
        ("write_text", ("hello",)),
        ("write_bytes", (b"hello",)),
        ("write_lines", (["hello"],)),
    ],
)
def test_write_methods_reject_trailing_separator(tmp_path, ovid, method, args):
    with pytest.raises(ValueError, match="trailing separator"):
        getattr(ovid, method)("dir/", *args)

    assert leftovers(tmp_path) == []


def test_line_endings_are_not_translated(tmp_path, ovid):
    ovid.write_text("f", "a\r\nb\rc\n")

    assert (tmp_path / "f").read_bytes() == b"a\r\nb\rc\n"


def test_encoding_and_errors_per_call(tmp_path, ovid):
    assert ovid.write_text("f", "é", encoding="latin-1") is True
    assert (tmp_path / "f").read_bytes() == b"\xe9"

    assert ovid.write_text("g", "é☃", encoding="ascii") is False
    assert last(ovid).outcome is OperationOutcome.ENCODING_ERROR
    assert ovid.write_text("g", "é☃", encoding="ascii", errors="replace") is True
    assert (tmp_path / "g").read_bytes() == b"??"


def test_constructor_encoding_and_errors(tmp_path):
    assert Ovid(tmp_path, encoding="latin-1").write_text("f", "é") is True
    assert (tmp_path / "f").read_bytes() == b"\xe9"
    assert Ovid(tmp_path, encoding="ascii", errors="ignore").write_text("g", "aé") is True
    assert (tmp_path / "g").read_bytes() == b"a"


def test_encode_error_leaves_the_original_intact(tmp_path, ovid):
    (tmp_path / "f").write_text("keep", encoding="utf-8")

    assert ovid.write_text("f", "é", encoding="ascii") is False

    assert (tmp_path / "f").read_text(encoding="utf-8") == "keep"
    assert leftovers(tmp_path) == ["f"]
    assert "UnicodeEncodeError" in last(ovid).error


# overwrite


def test_overwrite_replaces_content(tmp_path, ovid):
    ovid.write_text("f", "one")

    assert ovid.write_text("f", "two") is True
    assert (tmp_path / "f").read_text() == "two"


@pytest.mark.parametrize("atomic", [True, False])
def test_overwrite_false_on_existing_file(tmp_path, atomic):
    ovid = Ovid(tmp_path, atomic=atomic)
    (tmp_path / "f").write_text("keep")

    assert ovid.write_text("f", "new", overwrite=False) is False
    assert ovid.write_bytes("f", b"new", overwrite=False) is False

    assert (tmp_path / "f").read_text() == "keep"
    assert last(ovid).outcome is OperationOutcome.ALREADY_EXISTS
    assert leftovers(tmp_path) == ["f"]


@pytest.mark.parametrize("atomic", [True, False])
def test_overwrite_false_creates_a_missing_file(tmp_path, atomic):
    ovid = Ovid(tmp_path, atomic=atomic)

    assert ovid.write_text("f", "new", overwrite=False) is True
    assert (tmp_path / "f").read_text() == "new"
    assert leftovers(tmp_path) == ["f"]


def test_overwrite_false_loses_a_race_without_clobbering(tmp_path, ovid, monkeypatch):
    real_link = os.link

    def racing_link(src, dst):
        (tmp_path / "f").write_text("winner")
        real_link(src, dst)

    monkeypatch.setattr(os, "link", racing_link)

    assert ovid.write_text("f", "loser", overwrite=False) is False

    assert (tmp_path / "f").read_text() == "winner"
    assert last(ovid).outcome is OperationOutcome.ALREADY_EXISTS
    assert leftovers(tmp_path) == ["f"]


# Atomicity


@pytest.mark.parametrize("target", ["replace", "fsync"])
def test_failure_mid_write_keeps_the_original_and_leaves_no_temp_file(tmp_path, ovid, monkeypatch, target):
    (tmp_path / "f").write_text("original")

    def boom(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, target, boom)

    assert ovid.write_text("f", "replacement") is False

    assert (tmp_path / "f").read_text() == "original"
    assert leftovers(tmp_path) == ["f"]
    assert last(ovid).outcome is OperationOutcome.OTHER_ERROR


def test_failure_for_a_new_file_leaves_nothing(tmp_path, ovid, monkeypatch):
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("x")))

    assert ovid.write_text("f", "x") is False
    assert leftovers(tmp_path) == []


def test_non_atomic_mode_writes_in_place(tmp_path, monkeypatch):
    ovid = Ovid(tmp_path, atomic=False)
    (tmp_path / "f").write_text("old")
    inode = (tmp_path / "f").stat().st_ino
    monkeypatch.setattr(os, "replace", lambda *a, **k: pytest.fail("must not replace"))

    assert ovid.write_text("f", "new") is True

    assert (tmp_path / "f").read_text() == "new"
    if sys.platform != "win32":
        assert (tmp_path / "f").stat().st_ino == inode


def test_atomic_mode_replaces_the_file(tmp_path, ovid):
    (tmp_path / "f").write_text("old")
    inode = (tmp_path / "f").stat().st_ino

    assert ovid.write_text("f", "new") is True

    if sys.platform != "win32":
        assert (tmp_path / "f").stat().st_ino != inode


@posix_only
def test_permission_bits_are_preserved_on_replace(tmp_path, ovid):
    target = tmp_path / "f"
    target.write_text("old")
    target.chmod(0o640)

    assert ovid.write_text("f", "new") is True

    assert stat.S_IMODE(target.stat().st_mode) == 0o640


@posix_only
def test_a_new_file_follows_the_umask(tmp_path, ovid):
    previous = os.umask(0o022)
    try:
        ovid.write_text("f", "x")
    finally:
        os.umask(previous)

    assert stat.S_IMODE((tmp_path / "f").stat().st_mode) == 0o644


@posix_only
def test_symlink_survives_an_atomic_write(tmp_path, ovid):
    (tmp_path / "real").write_text("old")
    (tmp_path / "link").symlink_to("real")

    assert ovid.write_text("link", "new") is True

    assert (tmp_path / "link").is_symlink()
    assert (tmp_path / "real").read_text() == "new"


# Parents and destination type


def test_missing_parent_is_a_failure_by_default(tmp_path, ovid):
    assert ovid.write_text("a/b/f", "x") is False
    assert last(ovid).outcome is OperationOutcome.NOT_FOUND
    assert not (tmp_path / "a").exists()


@pytest.mark.parametrize("atomic", [True, False])
def test_create_parents(tmp_path, atomic):
    ovid = Ovid(tmp_path, create_parents=True, atomic=atomic)

    assert ovid.write_text("a/b/f", "x") is True
    assert (tmp_path / "a" / "b" / "f").read_text() == "x"
    assert ovid.append_text("c/d/g", "y") is True
    assert (tmp_path / "c" / "d" / "g").read_text() == "y"


def test_a_directory_destination_is_a_failure(tmp_path, ovid):
    (tmp_path / "d").mkdir()

    assert ovid.write_text("d", "x") is False
    assert last(ovid).outcome is OperationOutcome.WRONG_TYPE
    assert ovid.write_text("d", "x", overwrite=False) is False
    assert ovid.append_text("d", "x") is False
    assert (tmp_path / "d").is_dir()
    assert leftovers(tmp_path) == ["d"]


@posix_only
@not_root
def test_a_read_only_directory_is_a_failure(tmp_path, ovid):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o500)
    try:
        assert ovid.write_text("locked/f", "x") is False
        assert last(ovid).outcome is OperationOutcome.DENIED
    finally:
        locked.chmod(0o700)


def test_a_file_as_a_parent_is_a_failure(tmp_path, ovid):
    (tmp_path / "f").write_text("x")

    assert ovid.write_text("f/child", "x") is False
    assert last(ovid).outcome in (OperationOutcome.WRONG_TYPE, OperationOutcome.NOT_FOUND)


# write_lines


def test_write_lines(tmp_path, ovid):
    assert ovid.write_lines("f", ["a", "b"]) is True
    assert (tmp_path / "f").read_bytes() == b"a\nb\n"

    assert ovid.write_lines("g", (line for line in ["a", "b"]), newline="\r\n") is True
    assert (tmp_path / "g").read_bytes() == b"a\r\nb\r\n"


def test_write_lines_empty_has_no_trailing_newline(tmp_path, ovid):
    assert ovid.write_lines("f", []) is True

    assert (tmp_path / "f").read_bytes() == b""


def test_write_lines_one_empty_line(tmp_path, ovid):
    ovid.write_lines("f", [""])

    assert (tmp_path / "f").read_bytes() == b"\n"


def test_write_lines_validation(ovid):
    with pytest.raises(TypeError):
        ovid.write_lines("f", "abc")
    with pytest.raises(TypeError):
        ovid.write_lines("f", ["a", 1])
    with pytest.raises(TypeError):
        ovid.write_lines("f", ["a"], newline=1)
    with pytest.raises(ValueError):
        ovid.write_lines("f", ["a"], newline="\n\n")
    assert ovid.get_history() == ()


# Append


def test_append_text_creates_then_appends(tmp_path, ovid):
    assert ovid.append_text("f", "a") is True
    assert ovid.append_text("f", "é\r\n") is True

    assert (tmp_path / "f").read_bytes() == "aé\r\n".encode("utf-8")
    assert [r.operation for r in ovid.get_history()] == ["append_text"] * 2


def test_append_bytes(tmp_path, ovid):
    assert ovid.append_bytes("f", b"\x00\x01") is True
    assert ovid.append_bytes("f", bytearray(b"\x02")) is True

    assert (tmp_path / "f").read_bytes() == b"\x00\x01\x02"


def test_append_keeps_the_same_file(tmp_path, ovid):
    ovid.append_text("f", "a")
    inode = (tmp_path / "f").stat().st_ino

    ovid.append_text("f", "b")

    if sys.platform != "win32":
        assert (tmp_path / "f").stat().st_ino == inode


def test_append_missing_parent_and_encode_error(tmp_path, ovid):
    assert ovid.append_text("a/f", "x") is False
    assert last(ovid).outcome is OperationOutcome.NOT_FOUND
    (tmp_path / "f").write_text("keep")
    assert ovid.append_text("f", "é", encoding="ascii") is False
    assert last(ovid).outcome is OperationOutcome.ENCODING_ERROR
    assert (tmp_path / "f").read_text() == "keep"


# replace_text


def test_replace_text_all_and_counted(tmp_path, ovid):
    (tmp_path / "f").write_text("a-a-a")

    assert ovid.replace_text("f", "a", "b") is True
    assert (tmp_path / "f").read_text() == "b-b-b"
    assert last(ovid).count == 3

    (tmp_path / "f").write_text("a-a-a")
    assert ovid.replace_text("f", "a", "b", count=2) is True
    assert (tmp_path / "f").read_text() == "b-b-a"
    assert last(ovid).count == 2

    (tmp_path / "f").write_text("a")
    ovid.replace_text("f", "a", "b", count=5)
    assert last(ovid).count == 1


def test_replace_text_preserves_everything_else_byte_for_byte(tmp_path, ovid):
    original = "x\r\ny\rhéllo ☃\n  tail"
    (tmp_path / "f").write_bytes(original.encode("utf-8"))

    ovid.replace_text("f", "y", "Y")

    assert (tmp_path / "f").read_bytes() == original.replace("y", "Y").encode("utf-8")


def test_replace_text_no_match_leaves_the_file_untouched(tmp_path, ovid):
    target = tmp_path / "f"
    target.write_text("abc")
    os.utime(target, (1_000_000_000, 1_000_000_000))
    before = target.stat()
    report = EditReport()

    assert ovid.replace_text("f", "zzz", "y", report=report) is False

    after = target.stat()
    assert (after.st_mtime_ns, after.st_ino) == (before.st_mtime_ns, before.st_ino)
    assert target.read_text() == "abc"
    assert last(ovid).outcome is OperationOutcome.NO_MATCH
    assert (report.outcome, report.count) == (OperationOutcome.NO_MATCH, None)
    assert leftovers(tmp_path) == ["f"]


def test_replace_text_fills_in_the_report_on_success(tmp_path, ovid):
    (tmp_path / "f").write_text("aaa")
    report = EditReport()

    assert ovid.replace_text("f", "a", "b", report=report) is True

    assert (report.outcome, report.count) == (OperationOutcome.SUCCEEDED, 3)


def test_report_works_when_history_keeps_nothing(tmp_path):
    ovid = Ovid(tmp_path, history=OperationHistory(max_records=0))
    (tmp_path / "f").write_text("aa")
    report = EditReport()

    assert ovid.replace_text("f", "a", "b", report=report) is True

    assert (report.outcome, report.count) == (OperationOutcome.SUCCEEDED, 2)
    assert ovid.get_history() == ()


def test_replace_text_unreadable_file_returns_false(tmp_path, ovid):
    report = EditReport()

    assert ovid.replace_text("missing", "a", "b", report=report) is False
    assert report.outcome is OperationOutcome.NOT_FOUND
    assert not (tmp_path / "missing").exists()

    (tmp_path / "bad").write_bytes(b"\xff\xfe")
    assert ovid.replace_text("bad", "a", "b") is False
    assert last(ovid).outcome is OperationOutcome.ENCODING_ERROR
    assert (tmp_path / "bad").read_bytes() == b"\xff\xfe"

    (tmp_path / "d").mkdir()
    assert ovid.replace_text("d", "a", "b") is False


def test_edits_do_not_apply_a_lossy_decode_policy(tmp_path):
    ovid = Ovid(tmp_path, errors="replace")
    (tmp_path / "f").write_bytes(b"a\xff")

    assert ovid.replace_text("f", "a", "b") is False

    assert (tmp_path / "f").read_bytes() == b"a\xff"


def test_surrogateescape_edits_round_trip_invalid_bytes(tmp_path):
    ovid = Ovid(tmp_path, errors="surrogateescape")
    (tmp_path / "f").write_bytes(b"a\xffb")

    assert ovid.replace_text("f", "a", "c") is True

    assert (tmp_path / "f").read_bytes() == b"c\xffb"


def test_replace_text_failure_during_write_leaves_the_file(tmp_path, ovid, monkeypatch):
    (tmp_path / "f").write_text("abc")
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("x")))

    assert ovid.replace_text("f", "a", "z") is False

    assert (tmp_path / "f").read_text() == "abc"
    assert leftovers(tmp_path) == ["f"]


# insert_text


def test_insert_text_boundaries(tmp_path, ovid):
    (tmp_path / "f").write_text("abc")

    assert ovid.insert_text("f", "X", 0) is True
    assert (tmp_path / "f").read_text() == "Xabc"
    assert ovid.insert_text("f", "Y", 4) is True
    assert (tmp_path / "f").read_text() == "XabcY"
    assert ovid.insert_text("f", "Z", 2) is True
    assert (tmp_path / "f").read_text() == "XaZbcY"
    assert last(ovid).count == 1


def test_insert_text_offset_is_in_characters(tmp_path, ovid):
    (tmp_path / "f").write_text("é☃x", encoding="utf-8")

    ovid.insert_text("f", "-", 2)

    assert (tmp_path / "f").read_text(encoding="utf-8") == "é☃-x"


def test_insert_text_rejects_offset_inside_crlf(tmp_path, ovid):
    target = tmp_path / "f"
    with target.open("w", newline="") as stream:
        stream.write("a\r\nb")

    with pytest.raises(ValueError, match="split a CRLF"):
        ovid.insert_text("f", "X", 2)

    with target.open(newline="") as stream:
        assert stream.read() == "a\r\nb"


def test_insert_text_into_an_empty_file(tmp_path, ovid):
    (tmp_path / "f").write_text("")

    assert ovid.insert_text("f", "x", 0) is True
    assert (tmp_path / "f").read_text() == "x"


def test_insert_text_past_the_end_raises_and_leaves_the_file(tmp_path, ovid):
    (tmp_path / "f").write_text("abc")

    with pytest.raises(ValueError):
        ovid.insert_text("f", "X", 4)

    assert (tmp_path / "f").read_text() == "abc"
    assert leftovers(tmp_path) == ["f"]


def test_insert_text_missing_file(ovid):
    report = EditReport()

    assert ovid.insert_text("missing", "x", 0, report=report) is False
    assert report.outcome is OperationOutcome.NOT_FOUND


# truncate


def test_truncate_shrinks_and_extends(tmp_path, ovid):
    (tmp_path / "f").write_bytes(b"abcdef")

    assert ovid.truncate("f", 3) is True
    assert (tmp_path / "f").read_bytes() == b"abc"
    assert ovid.truncate("f", 5) is True
    assert (tmp_path / "f").read_bytes() == b"abc\x00\x00"
    assert ovid.truncate("f") is True
    assert (tmp_path / "f").read_bytes() == b""


def test_truncate_does_not_create_a_file(tmp_path, ovid):
    assert ovid.truncate("missing") is False
    assert last(ovid).outcome is OperationOutcome.NOT_FOUND
    assert leftovers(tmp_path) == []


# Invalid arguments


def test_invalid_arguments(ovid):
    with pytest.raises(TypeError):
        ovid.write_text(5, "x")
    with pytest.raises(ValueError):
        ovid.write_text("", "x")
    with pytest.raises(TypeError):
        ovid.write_text("f", b"x")
    with pytest.raises(TypeError):
        ovid.write_text("f", "x", overwrite="yes")
    with pytest.raises(TypeError):
        ovid.write_text("f", "x", encoding=5)
    with pytest.raises(TypeError):
        ovid.write_bytes("f", "x")
    with pytest.raises(TypeError):
        ovid.append_text("f", b"x")
    with pytest.raises(TypeError):
        ovid.append_bytes("f", "x")
    with pytest.raises(TypeError):
        ovid.replace_text("f", 1, "x")
    with pytest.raises(ValueError):
        ovid.replace_text("f", "", "x")
    with pytest.raises(ValueError):
        ovid.replace_text("f", "a", "x", count=0)
    with pytest.raises(ValueError):
        ovid.replace_text("f", "a", "x", count=-2)
    with pytest.raises(TypeError):
        ovid.replace_text("f", "a", "x", count=True)
    with pytest.raises(TypeError):
        ovid.replace_text("f", "a", "x", report=object())
    with pytest.raises(TypeError):
        ovid.insert_text("f", "x", 1.5)
    with pytest.raises(ValueError):
        ovid.insert_text("f", "x", -1)
    with pytest.raises(ValueError):
        ovid.insert_text("f", "", 0)
    with pytest.raises(ValueError):
        ovid.truncate("f", -1)
    with pytest.raises(TypeError):
        ovid.truncate("f", "1")
    with pytest.raises(TypeError):
        Ovid(root=5)
    with pytest.raises(TypeError):
        Ovid(history="x")
    with pytest.raises(TypeError):
        Ovid(livy="x")
    with pytest.raises(TypeError):
        Ovid(atomic="yes")
    with pytest.raises(TypeError):
        Ovid(create_parents=1)


def test_unknown_encoding_or_error_handler_raises_lookup_error(tmp_path, ovid):
    with pytest.raises(LookupError):
        ovid.write_text("f", "x", encoding="no-such-codec")
    with pytest.raises(LookupError):
        ovid.write_text("f", "x", errors="no-such-handler")
    with pytest.raises(LookupError):
        Ovid(tmp_path, encoding="no-such-codec")


def test_invalid_arguments_are_not_recorded(ovid):
    with pytest.raises(TypeError):
        ovid.write_text("f", b"x")

    assert ovid.get_history() == ()


# Root and history


def test_root_resolution_and_absolute_override(tmp_path):
    (tmp_path / "sub").mkdir()
    writer = Ovid(tmp_path / "sub")

    assert writer.write_text("a.txt", "a") is True
    assert writer.write_text("../b.txt", "b") is True
    assert writer.write_text(tmp_path / "c.txt", "c") is True

    assert sorted(p.name for p in tmp_path.iterdir()) == ["b.txt", "c.txt", "sub"]
    assert (tmp_path / "sub" / "a.txt").read_text() == "a"


def test_history_records_every_write_without_content(tmp_path, ovid):
    ovid.write_text("f", "secret-content")
    ovid.write_text("nope/f", "secret-content")

    first, second = ovid.get_history()
    assert (first.operation, first.component, first.succeeded) == ("write_text", "Ovid", True)
    assert first.path == str(tmp_path / "f")
    assert first.target is None
    assert second.succeeded is False
    assert "secret-content" not in str(first.to_dict())
    assert "secret-content" not in str(second.to_dict())
    assert ovid.history.failures() == (second,)


def test_ovid_cannot_clear_a_shared_history(ovid):
    assert not hasattr(ovid, "clear_history")


def test_shared_history_gives_one_ordered_timeline(tmp_path):
    history = OperationHistory()
    hero = Herodotus(tmp_path, history=history)
    reader = Cicero(tmp_path, history=history)
    writer = Ovid(tmp_path, history=history)

    hero.make_dir("d")
    writer.write_text("d/f", "x")
    reader.read_text("d/f")
    writer.append_text("d/f", "y")
    hero.exists("d/f")

    entries = history.entries()
    assert [r.component for r in entries] == ["Herodotus", "Ovid", "Cicero", "Ovid", "Herodotus"]
    assert [r.sequence for r in entries] == [1, 2, 3, 4, 5]
    assert reader.read_text("d/f") == "xy"


# Composition


def test_cicero_scriptor_ovid_round_trip_preserves_unrelated_text(tmp_path):
    original = '{\r\n  "name": "Auctor",   "retries": 3,\r\n  "debug": false\r\n}\r\n'
    (tmp_path / "settings.json").write_bytes(original.encode("utf-8"))
    reader, writer = Cicero(tmp_path), Ovid(tmp_path)

    text = reader.read_text("settings.json")
    assert writer.write_text("settings.json", set_value(text, "retries", 5)) is True

    result = reader.read_text("settings.json")
    assert get_value(result, "retries") == 5
    assert result == original.replace('"retries": 3', '"retries": 5')
