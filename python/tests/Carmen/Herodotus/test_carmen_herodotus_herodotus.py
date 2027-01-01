import os
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from Auctor.Carmen.Herodotus import FileInfo, Herodotus, OperationHistory, OperationOutcome
from Auctor.Carmen.Herodotus import herodotus as herodotus_module

posix_only = pytest.mark.skipif(sys.platform == "win32", reason="POSIX behavior")
not_root = pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores permission bits")


@pytest.fixture
def hero(tmp_path):
    return Herodotus(tmp_path)


def last(hero):
    return hero.get_last_operation()


@pytest.fixture
def symlinks(tmp_path):
    try:
        (tmp_path / "probe").symlink_to(tmp_path)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    (tmp_path / "probe").unlink()


# Predicates


def test_predicates_answer_true_and_false(tmp_path, hero):
    (tmp_path / "f.txt").write_text("x")
    (tmp_path / "d").mkdir()

    assert hero.exists("f.txt") and hero.exists("d")
    assert not hero.exists("nope")
    assert hero.is_file("f.txt") and not hero.is_file("d")
    assert hero.is_dir("d") and not hero.is_dir("f.txt")
    assert not hero.is_symlink("f.txt")


def test_symlink_predicate(tmp_path, hero, symlinks):
    (tmp_path / "f.txt").write_text("x")
    (tmp_path / "link").symlink_to(tmp_path / "f.txt")

    assert hero.is_symlink("link")


def test_false_predicate_is_recorded_as_succeeded(hero):
    assert hero.exists("nope") is False

    record = last(hero)
    assert record.operation == "exists"
    assert record.succeeded and record.outcome is OperationOutcome.SUCCEEDED


def test_predicate_error_returns_false_and_is_recorded(hero, monkeypatch):
    def deny(self):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "exists", deny)

    assert hero.exists("a") is False
    assert last(hero).outcome is OperationOutcome.DENIED


# list_dir and find


def test_list_dir_is_sorted_and_non_recursive(tmp_path, hero):
    for name in ("b.txt", "a.txt"):
        (tmp_path / name).touch()
    (tmp_path / "c" / "inner").mkdir(parents=True)

    assert hero.list_dir(".") == [tmp_path / "a.txt", tmp_path / "b.txt", tmp_path / "c"]


def test_list_dir_empty_directory_is_empty_but_succeeds(tmp_path, hero):
    assert hero.list_dir(".") == []
    assert last(hero).succeeded


def test_list_dir_missing_returns_empty_and_records_not_found(hero):
    assert hero.list_dir("nope") == []
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_list_dir_on_a_file_records_wrong_type(tmp_path, hero):
    (tmp_path / "f").touch()

    assert hero.list_dir("f") == []
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE


def test_find_recursive_by_default_and_sorted(tmp_path, hero):
    (tmp_path / "sub").mkdir()
    for name in ("b.py", "a.py", "sub/c.py", "sub/d.txt"):
        (tmp_path / name).touch()

    assert hero.find(".", "*.py") == [
        tmp_path / "a.py",
        tmp_path / "b.py",
        tmp_path / "sub" / "c.py",
    ]


def test_find_non_recursive(tmp_path, hero):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.py").touch()
    (tmp_path / "sub" / "c.py").touch()

    assert hero.find(".", "*.py", recursive=False) == [tmp_path / "a.py"]


def test_find_no_matches_is_empty_success(hero):
    assert hero.find(".", "*.zzz") == []
    assert last(hero).succeeded


def test_find_missing_base_is_a_failure(hero):
    assert hero.find("nope") == []
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_find_on_a_file_is_a_failure(tmp_path, hero):
    (tmp_path / "f").touch()

    assert hero.find("f") == []
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE


def test_find_validates_pattern(hero):
    with pytest.raises(TypeError):
        hero.find(".", 1)
    with pytest.raises(ValueError):
        hero.find(".", "")
    with pytest.raises(ValueError):
        hero.find(".", str(Path("absolute-pattern").resolve()))


# stat


def test_stat_file(tmp_path, hero):
    (tmp_path / "f.txt").write_text("hello")

    info = hero.stat("f.txt")

    assert isinstance(info, FileInfo)
    assert info.size == 5
    assert info.is_file and not info.is_dir and not info.is_symlink
    assert info.modified.endswith("+00:00")
    assert info.to_dict()["size"] == 5


def test_stat_directory_and_missing(tmp_path, hero):
    assert hero.stat(".").is_dir
    assert hero.stat("nope") is None
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_stat_follows_symlinks_and_flags_them(tmp_path, hero, symlinks):
    (tmp_path / "f.txt").write_text("abc")
    (tmp_path / "link").symlink_to(tmp_path / "f.txt")

    info = hero.stat("link")

    assert info.is_file and info.is_symlink and info.size == 3


def test_frozen_file_info():
    info = FileInfo(1, "t", True, False, False)
    with pytest.raises(FrozenInstanceError):
        info.size = 2


# make_dir


def test_make_dir_creates_parents(tmp_path, hero):
    assert hero.make_dir("a/b/c") is True
    assert (tmp_path / "a" / "b" / "c").is_dir()


def test_make_dir_existing_is_ok_by_default(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.make_dir("d") is True


def test_make_dir_existing_fails_without_exist_ok(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.make_dir("d", exist_ok=False) is False
    assert last(hero).outcome is OperationOutcome.ALREADY_EXISTS


def test_make_dir_missing_parent_fails_without_parents(hero):
    assert hero.make_dir("a/b", parents=False) is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_make_dir_over_a_file_fails(tmp_path, hero):
    (tmp_path / "f").touch()

    assert hero.make_dir("f") is False
    assert last(hero).outcome is OperationOutcome.ALREADY_EXISTS


def test_make_dir_permission_error_is_denied(hero, monkeypatch):
    def deny(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "mkdir", deny)

    assert hero.make_dir("d") is False
    assert last(hero).outcome is OperationOutcome.DENIED
    assert "PermissionError" in last(hero).error


@posix_only
@not_root
def test_make_dir_in_read_only_directory_is_denied(tmp_path, hero):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o500)
    try:
        assert hero.make_dir("locked/inner") is False
        assert last(hero).outcome is OperationOutcome.DENIED
    finally:
        locked.chmod(0o700)


# remove_file


def test_remove_file(tmp_path, hero):
    (tmp_path / "f").touch()

    assert hero.remove_file("f") is True
    assert not (tmp_path / "f").exists()


def test_remove_file_missing(hero):
    assert hero.remove_file("nope") is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_remove_file_never_removes_a_directory(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.remove_file("d") is False
    assert (tmp_path / "d").is_dir()
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE


def test_remove_file_removes_a_symlink_not_its_target(tmp_path, hero, symlinks):
    (tmp_path / "d").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "d", target_is_directory=True)

    assert hero.remove_file("link") is True
    assert (tmp_path / "d").is_dir()
    assert not (tmp_path / "link").is_symlink()


# remove_dir


def test_remove_empty_dir(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.remove_dir("d") is True
    assert not (tmp_path / "d").exists()


def test_remove_non_empty_dir_requires_recursive(tmp_path, hero):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").touch()

    assert hero.remove_dir("d") is False
    assert (tmp_path / "d" / "f").exists()
    assert last(hero).outcome is OperationOutcome.NOT_EMPTY


def test_remove_dir_recursive(tmp_path, hero):
    (tmp_path / "d" / "e").mkdir(parents=True)
    (tmp_path / "d" / "e" / "f").touch()

    assert hero.remove_dir("d", recursive=True) is True
    assert not (tmp_path / "d").exists()


def test_remove_dir_missing_and_wrong_type(tmp_path, hero):
    (tmp_path / "f").touch()

    assert hero.remove_dir("nope") is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND
    assert hero.remove_dir("f") is False
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE
    assert hero.remove_dir("f", recursive=True) is False
    assert (tmp_path / "f").exists()


def test_remove_dir_recursive_refuses_a_symlink(tmp_path, hero, symlinks):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").touch()
    (tmp_path / "link").symlink_to(tmp_path / "d", target_is_directory=True)

    assert hero.remove_dir("link", recursive=True) is False
    assert (tmp_path / "d" / "f").exists()


# copy


def test_copy_file(tmp_path, hero):
    (tmp_path / "a").write_bytes(b"data")

    assert hero.copy("a", "b") is True
    assert (tmp_path / "b").read_bytes() == b"data"
    assert (tmp_path / "a").exists()
    record = last(hero)
    assert record.path == str(tmp_path / "a") and record.target == str(tmp_path / "b")


def test_copy_missing_source(hero):
    assert hero.copy("nope", "b") is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_copy_missing_destination_parent(tmp_path, hero):
    (tmp_path / "a").touch()

    assert hero.copy("a", "no/dir/b") is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_copy_does_not_overwrite_by_default(tmp_path, hero):
    (tmp_path / "a").write_text("new")
    (tmp_path / "b").write_text("old")

    assert hero.copy("a", "b") is False
    assert (tmp_path / "b").read_text() == "old"
    assert last(hero).outcome is OperationOutcome.ALREADY_EXISTS


def test_copy_overwrite(tmp_path, hero):
    (tmp_path / "a").write_text("new")
    (tmp_path / "b").write_text("old")

    assert hero.copy("a", "b", overwrite=True) is True
    assert (tmp_path / "b").read_text() == "new"


def test_failed_copy_overwrite_preserves_destination(tmp_path, hero, monkeypatch):
    (tmp_path / "a").write_text("new")
    (tmp_path / "b").write_text("old")

    def fail_copy(source, destination):
        Path(destination).write_text("partial")
        raise OSError("disk full")

    monkeypatch.setattr(herodotus_module.shutil, "copy2", fail_copy)
    assert hero.copy("a", "b", overwrite=True) is False
    assert last(hero).outcome is OperationOutcome.OTHER_ERROR
    assert (tmp_path / "b").read_text() == "old"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["a", "b"]


def test_copy_onto_a_directory_fails(tmp_path, hero):
    (tmp_path / "a").touch()
    (tmp_path / "d").mkdir()

    assert hero.copy("a", "d") is False
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE


def test_copy_directory_needs_recursive(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.copy("d", "e") is False
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE
    assert not (tmp_path / "e").exists()


def test_copy_directory_recursive(tmp_path, hero):
    (tmp_path / "d" / "sub").mkdir(parents=True)
    (tmp_path / "d" / "sub" / "f").write_text("x")

    assert hero.copy("d", "e", recursive=True) is True
    assert (tmp_path / "e" / "sub" / "f").read_text() == "x"


def test_copy_directory_onto_existing_requires_overwrite(tmp_path, hero):
    (tmp_path / "d").mkdir()
    (tmp_path / "e").mkdir()

    assert hero.copy("d", "e", recursive=True) is False
    assert last(hero).outcome is OperationOutcome.ALREADY_EXISTS
    assert hero.copy("d", "e", recursive=True, overwrite=True) is True


def test_copy_directory_into_itself_fails(tmp_path, hero):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").touch()

    assert hero.copy("d", "d/inner", recursive=True) is False
    assert not (tmp_path / "d" / "inner").exists()


def test_failed_exclusive_copy_leaves_no_partial_file(tmp_path, hero, monkeypatch):
    (tmp_path / "a").write_text("x")

    def fail(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(herodotus_module.shutil, "copyfileobj", fail)

    assert hero.copy("a", "b") is False
    assert not (tmp_path / "b").exists()


# move


def test_move_file(tmp_path, hero):
    (tmp_path / "a").write_text("x")

    assert hero.move("a", "b") is True
    assert not (tmp_path / "a").exists()
    assert (tmp_path / "b").read_text() == "x"


def test_move_directory(tmp_path, hero):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").touch()

    assert hero.move("d", "e") is True
    assert (tmp_path / "e" / "f").exists()


def test_move_missing_source(hero):
    assert hero.move("nope", "b") is False
    assert last(hero).outcome is OperationOutcome.NOT_FOUND


def test_move_does_not_overwrite_by_default(tmp_path, hero):
    (tmp_path / "a").write_text("new")
    (tmp_path / "b").write_text("old")

    assert hero.move("a", "b") is False
    assert (tmp_path / "a").read_text() == "new"
    assert (tmp_path / "b").read_text() == "old"
    assert last(hero).outcome is OperationOutcome.ALREADY_EXISTS


def test_move_overwrite(tmp_path, hero):
    (tmp_path / "a").write_text("new")
    (tmp_path / "b").write_text("old")

    assert hero.move("a", "b", overwrite=True) is True
    assert (tmp_path / "b").read_text() == "new"


def test_move_never_treats_an_existing_directory_as_a_parent(tmp_path, hero):
    (tmp_path / "a").touch()
    (tmp_path / "d").mkdir()

    assert hero.move("a", "d", overwrite=True) is False
    assert (tmp_path / "a").exists()
    assert last(hero).outcome is OperationOutcome.WRONG_TYPE


def test_move_directory_into_itself_fails(tmp_path, hero):
    (tmp_path / "d").mkdir()

    assert hero.move("d", "d/inner") is False
    assert (tmp_path / "d").is_dir()


def test_move_across_devices_falls_back_to_copy_and_delete(tmp_path, hero, monkeypatch):
    (tmp_path / "a").write_text("x")
    real_replace = os.replace

    def cross_device(src, dst):
        if Path(src).name == "a":
            raise OSError(herodotus_module.errno.EXDEV, "cross-device")
        real_replace(src, dst)

    monkeypatch.setattr(herodotus_module.os, "replace", cross_device)

    assert hero.move("a", "b") is True
    monkeypatch.setattr(herodotus_module.os, "replace", real_replace)
    assert (tmp_path / "b").read_text() == "x"
    assert not (tmp_path / "a").exists()


# Arguments, root, and history


@pytest.mark.parametrize("bad", [1, None, b"a", ["a"]])
def test_wrong_path_type_raises_type_error(hero, bad):
    for call in (hero.exists, hero.list_dir, hero.stat, hero.make_dir, hero.remove_file):
        with pytest.raises(TypeError):
            call(bad)
    with pytest.raises(TypeError):
        hero.copy(bad, "b")
    with pytest.raises(TypeError):
        hero.move("a", bad)


def test_empty_path_raises_value_error(hero):
    with pytest.raises(ValueError):
        hero.exists("")


def test_invalid_arguments_are_not_recorded(hero):
    with pytest.raises(TypeError):
        hero.exists(1)

    assert len(hero.history) == 0


def test_constructor_validates_root_history_and_livy():
    with pytest.raises(TypeError):
        Herodotus(root=1)
    with pytest.raises(ValueError):
        Herodotus(root="")
    with pytest.raises(TypeError):
        Herodotus(history=[])
    with pytest.raises(TypeError):
        Herodotus(livy="log")


def test_root_is_prefixed_to_relative_paths(tmp_path):
    (tmp_path / "f").touch()

    assert Herodotus(tmp_path).exists("f")
    assert Herodotus(str(tmp_path)).exists(Path("f"))


def test_without_root_paths_are_used_as_given(tmp_path):
    (tmp_path / "f").touch()

    assert Herodotus().exists(tmp_path / "f")


def test_absolute_path_replaces_root(tmp_path):
    (tmp_path / "f").touch()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    assert Herodotus(elsewhere).exists(tmp_path / "f")


def test_parent_references_are_allowed(tmp_path):
    (tmp_path / "f").touch()
    (tmp_path / "sub").mkdir()

    assert Herodotus(tmp_path / "sub").exists("../f")


def test_every_attempt_is_recorded_with_resolved_path(tmp_path, hero):
    hero.make_dir("d")
    hero.remove_dir("nope")
    hero.exists("d")

    entries = hero.get_history()

    assert [(e.operation, e.succeeded) for e in entries] == [
        ("make_dir", True),
        ("remove_dir", False),
        ("exists", True),
    ]
    assert entries[0].path == str(tmp_path / "d")
    assert entries[1].error.startswith("FileNotFoundError")
    assert all(e.component == "Herodotus" for e in entries)


def test_history_helpers(hero):
    hero.exists("a")

    assert hero.get_last_operation() is hero.history.last()
    assert len(hero.get_history()) == 1
    hero.clear_history()
    assert hero.get_history() == ()


def test_history_can_be_shared_between_instances(tmp_path):
    shared = OperationHistory(10)
    first, second = Herodotus(tmp_path, history=shared), Herodotus(tmp_path, history=shared)

    first.exists("a")
    second.exists("b")

    assert [e.sequence for e in shared.entries()] == [1, 2]
    assert first.history is second.history is shared


def test_each_instance_has_its_own_history_by_default(tmp_path):
    first, second = Herodotus(tmp_path), Herodotus(tmp_path)

    first.exists("a")

    assert len(second.history) == 0
