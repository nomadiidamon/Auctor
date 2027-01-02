import os
import sys

import pytest

from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import Herodotus, OperationHistory, OperationOutcome
from Auctor.Scriptor.Lines import LineReader

not_root = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores permission bits")
posix_only = pytest.mark.skipif(sys.platform == "win32", reason="POSIX behavior")


@pytest.fixture
def cicero(tmp_path):
    return Cicero(tmp_path)


def last(cicero):
    return cicero.get_last_operation()


# Success


def test_read_text_and_bytes(tmp_path, cicero):
    (tmp_path / "f.txt").write_bytes("héllo ☃".encode("utf-8"))

    assert cicero.read_text("f.txt") == "héllo ☃"
    assert cicero.read_bytes("f.txt") == "héllo ☃".encode("utf-8")
    assert [r.outcome for r in cicero.get_history()] == [OperationOutcome.SUCCEEDED] * 2


def test_empty_file_is_empty_not_none(tmp_path, cicero):
    (tmp_path / "e").write_bytes(b"")

    assert cicero.read_text("e") == ""
    assert cicero.read_bytes("e") == b""
    assert cicero.read_chunk("e", 0, 10) == b""
    assert cicero.read_text("missing") is None


def test_line_endings_are_preserved(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"a\r\nb\rc\n")

    assert cicero.read_text("f") == "a\r\nb\rc\n"


def test_encoding_and_errors_per_call(tmp_path, cicero):
    (tmp_path / "f").write_bytes("é".encode("latin-1"))

    assert cicero.read_text("f", encoding="latin-1") == "é"
    assert cicero.read_text("f") is None
    assert cicero.read_text("f", errors="replace") == "\ufffd"
    assert cicero.read_text("f", errors="ignore") == ""


def test_constructor_encoding_and_errors(tmp_path):
    (tmp_path / "f").write_bytes("é".encode("latin-1"))

    assert Cicero(tmp_path, encoding="latin-1").read_text("f") == "é"
    assert Cicero(tmp_path, errors="replace").read_text("f") == "\ufffd"


def test_bom_is_kept_unless_the_caller_chooses_utf8_sig(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"\xef\xbb\xbfhi")

    assert cicero.read_text("f") == "\ufeffhi"
    assert cicero.read_text("f", encoding="utf-8-sig") == "hi"


# max_bytes


def test_max_bytes_boundary(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"abcd")

    assert cicero.read_bytes("f", max_bytes=4) == b"abcd"
    assert cicero.read_bytes("f", max_bytes=3) is None
    assert last(cicero).outcome is OperationOutcome.TOO_LARGE
    assert cicero.read_text("f", max_bytes=3) is None
    assert cicero.read_text("f", max_bytes=100) == "abcd"


def test_max_bytes_zero(tmp_path, cicero):
    (tmp_path / "e").write_bytes(b"")
    (tmp_path / "f").write_bytes(b"x")

    assert cicero.read_bytes("e", max_bytes=0) == b""
    assert cicero.read_bytes("f", max_bytes=0) is None


# read_chunk


def test_read_chunk_bounds(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"0123456789")

    assert cicero.read_chunk("f", 0, 4) == b"0123"
    assert cicero.read_chunk("f", 8, 4) == b"89"
    assert cicero.read_chunk("f", 10, 4) == b""
    assert cicero.read_chunk("f", 50, 4) == b""
    assert cicero.read_chunk("f", 2, 0) == b""
    assert cicero.read_chunk("missing", 0, 1) is None


# Expected failures


def test_missing_file(cicero):
    assert cicero.read_text("nope") is None
    assert cicero.read_bytes("nope") is None
    assert last(cicero).outcome is OperationOutcome.NOT_FOUND
    assert "FileNotFoundError" in last(cicero).error


def test_directory_is_not_a_file(tmp_path, cicero):
    (tmp_path / "d").mkdir()

    assert cicero.read_text("d") is None
    assert last(cicero).outcome in (OperationOutcome.WRONG_TYPE, OperationOutcome.DENIED)


@posix_only
def test_fifo_is_rejected_without_blocking(tmp_path, cicero):
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)

    assert cicero.read_text("pipe", max_bytes=1) is None
    assert last(cicero).outcome is OperationOutcome.WRONG_TYPE
    assert cicero.read_bytes("pipe") is None
    assert last(cicero).outcome is OperationOutcome.WRONG_TYPE


def test_not_a_directory_parent(tmp_path, cicero):
    (tmp_path / "f").write_text("x")

    assert cicero.read_text("f/child") is None
    assert last(cicero).outcome in (OperationOutcome.WRONG_TYPE, OperationOutcome.NOT_FOUND)


@posix_only
@not_root
def test_permission_denied(tmp_path, cicero):
    target = tmp_path / "secret"
    target.write_text("x")
    target.chmod(0)
    try:
        assert cicero.read_text("secret") is None
        assert last(cicero).outcome is OperationOutcome.DENIED
    finally:
        target.chmod(0o600)


def test_decode_error_is_an_encoding_error(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"\xff\xfe\xfa")

    assert cicero.read_text("f") is None
    assert last(cicero).outcome is OperationOutcome.ENCODING_ERROR
    assert "UnicodeDecodeError" in last(cicero).error


# Invalid arguments


def test_invalid_arguments(cicero):
    with pytest.raises(TypeError):
        cicero.read_text(5)
    with pytest.raises(ValueError):
        cicero.read_text("")
    with pytest.raises(TypeError):
        cicero.read_text("f", encoding=5)
    with pytest.raises(TypeError):
        cicero.read_text("f", errors=None or 5)
    with pytest.raises(TypeError):
        cicero.read_bytes("f", max_bytes="1")
    with pytest.raises(TypeError):
        cicero.read_bytes("f", max_bytes=True)
    with pytest.raises(ValueError):
        cicero.read_bytes("f", max_bytes=-1)
    with pytest.raises(TypeError):
        cicero.read_chunk("f", 1.5, 1)
    with pytest.raises(ValueError):
        cicero.read_chunk("f", -1, 1)
    with pytest.raises(ValueError):
        cicero.read_chunk("f", 0, -1)
    with pytest.raises(TypeError):
        Cicero(root=5)
    with pytest.raises(TypeError):
        Cicero(history="x")
    with pytest.raises(TypeError):
        Cicero(livy="x")


def test_unknown_encoding_or_error_handler_raises_lookup_error(tmp_path, cicero):
    with pytest.raises(LookupError):
        cicero.read_text("f", encoding="no-such-codec")
    with pytest.raises(LookupError):
        cicero.read_text("f", errors="no-such-handler")
    with pytest.raises(LookupError):
        Cicero(tmp_path, encoding="no-such-codec")


def test_invalid_arguments_are_not_recorded(cicero):
    with pytest.raises(ValueError):
        cicero.read_chunk("f", -1, 1)

    assert cicero.get_history() == ()


# Root and history


def test_root_resolution_and_absolute_override(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    reader = Cicero(tmp_path / "sub")

    assert reader.read_text("a.txt") == "a"
    assert reader.read_text("../b.txt") == "b"
    assert reader.read_text(tmp_path / "b.txt") == "b"
    assert Cicero().read_text(tmp_path / "a.txt") is None


def test_history_records_every_read_without_content(tmp_path, cicero):
    (tmp_path / "f").write_text("secret-content")

    cicero.read_text("f")
    cicero.read_text("nope")

    first, second = cicero.get_history()
    assert (first.operation, first.component, first.succeeded) == ("read_text", "Cicero", True)
    assert first.path == str(tmp_path / "f")
    assert second.succeeded is False
    assert "secret-content" not in str(first.to_dict())
    assert cicero.history.failures() == (second,)


def test_cicero_cannot_clear_a_shared_history(cicero):
    assert not hasattr(cicero, "clear_history")


def test_shared_history_gives_one_timeline(tmp_path):
    history = OperationHistory()
    hero = Herodotus(tmp_path, history=history)
    reader = Cicero(tmp_path, history=history)

    hero.make_dir("d")
    reader.read_text("d/none")
    hero.exists("d")

    assert [r.component for r in history.entries()] == ["Herodotus", "Cicero", "Herodotus"]
    assert [r.sequence for r in history.entries()] == [1, 2, 3]


# Composition


def test_text_feeds_a_line_reader(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"a\r\nb\n")

    text = cicero.read_text("f")
    assert text is not None
    reader = LineReader(text)

    assert reader.read_next_line() == "a\r\n"
    assert reader.read_next_line() == "b\n"
    assert reader.read_next_line() is None


# open_lines


def test_open_lines_returns_a_reader_that_keeps_line_endings(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"a\r\nb\rc\n\nd")

    reader = cicero.open_lines("f")

    assert isinstance(reader, LineReader)
    lines = []
    while (line := reader.read_next_line()) is not None:
        lines.append(line)
    assert lines == ["a\r\n", "b\r", "c\n", "\n", "d"]
    assert "".join(lines) == "a\r\nb\rc\n\nd"


def test_open_lines_keepends_false(tmp_path, cicero):
    (tmp_path / "f").write_bytes(b"a\r\nb\n")

    reader = cicero.open_lines("f", keepends=False)

    assert [reader.read_next_line(), reader.read_next_line()] == ["a", "b"]
    assert reader.read_next_line() is None


def test_open_lines_empty_file_is_an_exhausted_reader_not_none(tmp_path, cicero):
    (tmp_path / "e").write_bytes(b"")

    reader = cicero.open_lines("e")

    assert reader is not None
    assert reader.is_exhausted
    assert reader.read_next_line() is None


def test_open_lines_failures_return_none_and_are_recorded(tmp_path, cicero):
    (tmp_path / "bad").write_bytes(b"\xff")
    (tmp_path / "big").write_bytes(b"abc")

    assert cicero.open_lines("missing") is None
    assert last(cicero).outcome is OperationOutcome.NOT_FOUND
    assert cicero.open_lines("bad") is None
    assert last(cicero).outcome is OperationOutcome.ENCODING_ERROR
    assert cicero.open_lines("big", max_bytes=1) is None
    assert last(cicero).outcome is OperationOutcome.TOO_LARGE
    assert [r.operation for r in cicero.get_history()] == ["open_lines"] * 3


def test_open_lines_is_one_history_record_and_honors_encoding(tmp_path, cicero):
    (tmp_path / "f").write_bytes("é\n".encode("latin-1"))

    reader = cicero.open_lines("f", encoding="latin-1")

    assert reader.read_next_line() == "é\n"
    assert len(cicero.get_history()) == 1
    assert last(cicero).operation == "open_lines"


def test_open_lines_invalid_arguments(cicero):
    with pytest.raises(TypeError):
        cicero.open_lines("f", keepends="yes")
    with pytest.raises(ValueError):
        cicero.open_lines("f", max_bytes=-1)
    with pytest.raises(LookupError):
        cicero.open_lines("f", encoding="no-such-codec")
    assert cicero.get_history() == ()
