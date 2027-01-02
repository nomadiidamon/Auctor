import threading

import pytest

from Auctor import Auctor
from Auctor.Carmen.Cicero import Cicero
from Auctor.Carmen.Herodotus import Herodotus, OperationHistory, OperationOutcome
from Auctor.Carmen.Ovid import Ovid


@pytest.fixture
def symlinks(tmp_path):
    try:
        (tmp_path / "probe").symlink_to(tmp_path)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    (tmp_path / "probe").unlink()


# Unicode


def test_utf8_bom_is_kept_by_utf8_and_removed_by_utf8_sig(tmp_path):
    (tmp_path / "f").write_bytes(b"\xef\xbb\xbfhi")
    cicero = Cicero(tmp_path)

    assert cicero.read_text("f") == "\ufeffhi"
    assert cicero.read_text("f", encoding="utf-8-sig") == "hi"
    reader = cicero.open_lines("f", encoding="utf-8-sig")
    assert reader.read_next_line() == "hi"


def test_non_bmp_characters_round_trip_and_count_in_bytes(tmp_path):
    ovid, cicero = Ovid(tmp_path), Cicero(tmp_path)
    text = "a\U0001f600b"

    assert ovid.write_text("f", text) is True
    assert (tmp_path / "f").read_bytes() == b"a\xf0\x9f\x98\x80b"
    assert cicero.read_text("f") == text
    assert cicero.read_text("f", max_bytes=6) == text
    assert cicero.read_text("f", max_bytes=5) is None


def test_invalid_bytes_follow_the_errors_handler(tmp_path):
    (tmp_path / "f").write_bytes(b"ok\xff\xfeend")
    cicero = Cicero(tmp_path)

    assert cicero.read_text("f") is None
    assert cicero.get_last_operation().outcome is OperationOutcome.ENCODING_ERROR
    assert cicero.open_lines("f") is None
    assert cicero.read_text("f", errors="replace") == "ok\ufffd\ufffdend"
    assert cicero.read_text("f", errors="surrogateescape") == "ok\udcff\udcfeend"
    assert cicero.open_lines("f", errors="surrogateescape").read_next_line() == "ok\udcff\udcfeend"


def test_surrogateescape_text_writes_back_the_original_bytes(tmp_path):
    (tmp_path / "f").write_bytes(b"ok\xff\xfeend")
    text = Cicero(tmp_path).read_text("f", errors="surrogateescape")

    assert Ovid(tmp_path).write_text("g", text, errors="surrogateescape") is True
    assert (tmp_path / "g").read_bytes() == b"ok\xff\xfeend"


def test_unencodable_text_fails_without_creating_the_file(tmp_path):
    ovid = Ovid(tmp_path)

    assert ovid.write_text("f", "\ud800") is False
    assert ovid.get_last_operation().outcome is OperationOutcome.ENCODING_ERROR
    assert not (tmp_path / "f").exists()


# Line endings


def test_cicero_open_lines_handles_cr_only_and_mixed_endings(tmp_path):
    (tmp_path / "cr").write_bytes(b"a\rb\rc")
    (tmp_path / "mixed").write_bytes(b"a\r\nb\nc\rd")
    cicero = Cicero(tmp_path)

    def read_all(reader):
        lines = []
        while (line := reader.read_next_line()) is not None:
            lines.append(line)
        return lines

    assert read_all(cicero.open_lines("cr")) == ["a\r", "b\r", "c"]
    assert read_all(cicero.open_lines("mixed")) == ["a\r\n", "b\n", "c\r", "d"]
    assert read_all(cicero.open_lines("mixed", keepends=False)) == ["a", "b", "c", "d"]


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_ovid_write_lines_uses_the_requested_ending(tmp_path, newline):
    assert Ovid(tmp_path).write_lines("f", ["a", "b"], newline=newline) is True
    assert (tmp_path / "f").read_bytes() == f"a{newline}b{newline}".encode()


# Paths


def test_spaces_and_non_ascii_names_work(tmp_path):
    ovid, cicero = Ovid(tmp_path, create_parents=True), Cicero(tmp_path)

    assert ovid.write_text("sp ace/\u00f1 \u00e9\u2603.txt", "x") is True
    assert cicero.read_text("sp ace/\u00f1 \u00e9\u2603.txt") == "x"


def test_absolute_paths_and_dot_dot_ignore_root_as_a_sandbox(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "outside.txt").write_text("out", encoding="utf-8")
    cicero = Cicero(tmp_path / "sub")

    assert cicero.read_text(str(tmp_path / "outside.txt")) == "out"
    assert cicero.read_text("../outside.txt") == "out"


def test_symlink_loops_and_dangling_links_fail_without_raising(tmp_path, symlinks):
    (tmp_path / "loop1").symlink_to("loop2")
    (tmp_path / "loop2").symlink_to("loop1")
    (tmp_path / "dangling").symlink_to("nowhere")
    history = OperationHistory()
    cicero = Cicero(tmp_path, history=history)
    herodotus = Herodotus(tmp_path, history=history)

    assert cicero.read_text("loop1") is None
    assert cicero.get_last_operation().outcome is OperationOutcome.SYMLINK_LOOP
    assert cicero.read_text("dangling") is None
    assert herodotus.exists("loop1") is False
    assert herodotus.exists("dangling") is False
    assert herodotus.is_symlink("dangling") is True
    assert herodotus.stat("loop1") is None
    assert sorted(path.name for path in herodotus.list_dir(".")) == ["dangling", "loop1", "loop2"]
    assert all(record.outcome is not OperationOutcome.OTHER_ERROR for record in history.entries())


def test_writing_through_a_dangling_link_creates_its_target(tmp_path, symlinks):
    (tmp_path / "dangling").symlink_to("target.txt")

    assert Ovid(tmp_path).write_text("dangling", "x") is True
    assert (tmp_path / "target.txt").read_text(encoding="utf-8") == "x"
    assert (tmp_path / "dangling").is_symlink()


# Limits


def test_history_at_its_limit_drops_the_oldest_records(tmp_path):
    (tmp_path / "f").write_text("x", encoding="utf-8")
    history = OperationHistory(5)
    cicero = Cicero(tmp_path, history=history)

    for _ in range(12):
        cicero.read_text("f")

    assert len(history) == 5
    assert [record.sequence for record in history.entries()] == [8, 9, 10, 11, 12]


def test_zero_length_history_keeps_nothing(tmp_path):
    (tmp_path / "f").write_text("x", encoding="utf-8")
    history = OperationHistory(0)

    assert Cicero(tmp_path, history=history).read_text("f") == "x"
    assert len(history) == 0


@pytest.mark.parametrize("size, limit, expected", [(1000, 1000, True), (1000, 999, False), (0, 0, True)])
def test_max_bytes_boundary_for_larger_files(tmp_path, size, limit, expected):
    (tmp_path / "f").write_bytes(b"x" * size)

    result = Cicero(tmp_path).read_bytes("f", max_bytes=limit)

    assert (result is not None) is expected


# Concurrency


def test_two_auctor_objects_work_in_parallel_without_sharing_history(tmp_path):
    errors = []

    def work(auctor, name):
        try:
            for index in range(25):
                assert auctor.ovid.write_text(f"{name}{index}.txt", name * 10) is True
                assert auctor.cicero.read_text(f"{name}{index}.txt") == name * 10
        except BaseException as error:  # reported after the threads join
            errors.append(error)

    with Auctor(root=tmp_path, enable_logging=False) as first, Auctor(root=tmp_path, enable_logging=False) as second:
        threads = [threading.Thread(target=work, args=pair) for pair in ((first, "A"), (second, "B"))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert errors == []
        assert len(first.history) == 50 and len(second.history) == 50
        assert first.history is not second.history


def test_concurrent_atomic_writes_to_one_file_leave_one_writers_content(tmp_path):
    errors = []

    def work(name):
        try:
            ovid = Ovid(tmp_path)
            for _ in range(20):
                assert ovid.write_text("shared.txt", name * 500) in (True, False)
        except BaseException as error:  # reported after the threads join
            errors.append(error)

    threads = [threading.Thread(target=work, args=(name,)) for name in "abcd"]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    final = (tmp_path / "shared.txt").read_text(encoding="utf-8")
    assert len(final) == 500 and len(set(final)) == 1
    assert [path.name for path in tmp_path.iterdir()] == ["shared.txt"]
