from __future__ import annotations

import errno
import os
import shutil
import stat as stat_module
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional

from Auctor.Carmen._contract import PathLike, resolve_path, validate_root
from Auctor.Livy import Category, Livy

from ._recording import Recorder
from .history import OperationHistory, OperationRecord


@dataclass(frozen=True)
class FileInfo:
    """Basic facts about a filesystem entry."""

    size: int
    modified: str
    is_file: bool
    is_dir: bool
    is_symlink: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "size": self.size,
            "modified": self.modified,
            "is_file": self.is_file,
            "is_dir": self.is_dir,
            "is_symlink": self.is_symlink,
        }


def _reject_nesting(source: Path, destination: Path) -> None:
    if not os.path.isdir(source):
        return
    src, dst = os.path.realpath(source), os.path.realpath(destination)
    if dst == src or dst.startswith(src + os.sep):
        raise OSError(errno.EINVAL, "cannot place a directory inside itself", str(source))


def _require_dir(path: Path) -> None:
    if not stat_module.S_ISDIR(os.stat(path).st_mode):
        raise NotADirectoryError(errno.ENOTDIR, "not a directory", str(path))


class Herodotus:
    """Filesystem discovery and mutation, with a history of every attempt.

    `root` is path context (`root / path`), not authorization: absolute paths
    replace it and `..` is allowed. Expected failures return `False`, `None`,
    or an empty list; invalid arguments raise `TypeError` or `ValueError`.
    """

    def __init__(
        self,
        root: Optional[PathLike] = None,
        history: Optional[OperationHistory] = None,
        livy: Optional[Livy | Category] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        self._root = validate_root(root)
        self._recorder = Recorder("Herodotus", history, livy)

    @property
    def history(self) -> OperationHistory:
        return self._recorder.history

    def get_history(self) -> tuple[OperationRecord, ...]:
        return self.history.entries()

    def get_last_operation(self) -> Optional[OperationRecord]:
        return self.history.last()

    def clear_history(self) -> None:
        self.history.clear()

    # Discovery

    def exists(self, path: PathLike) -> bool:
        return self._predicate("exists", path, lambda p: p.exists())

    def is_file(self, path: PathLike) -> bool:
        return self._predicate("is_file", path, lambda p: p.is_file())

    def is_dir(self, path: PathLike) -> bool:
        return self._predicate("is_dir", path, lambda p: p.is_dir())

    def is_symlink(self, path: PathLike) -> bool:
        return self._predicate("is_symlink", path, lambda p: p.is_symlink())

    def list_dir(self, path: PathLike) -> list[Path]:
        """Sorted entries of a directory, non-recursive; empty on failure."""
        resolved = resolve_path(self._root, path)

        def action() -> list[Path]:
            return sorted(resolved.iterdir())

        return self._recorder.run("list_dir", resolved, action, [])

    def find(self, path: PathLike, pattern: str = "*", recursive: bool = True) -> list[Path]:
        """Sorted glob matches under a directory; empty on failure."""
        resolved = resolve_path(self._root, path)
        if not isinstance(pattern, str):
            raise TypeError("pattern must be a str")
        if not pattern:
            raise ValueError("pattern must not be empty")
        if Path(pattern).is_absolute():
            raise ValueError("pattern must be relative")

        def action() -> list[Path]:
            # Older glob implementations return nothing, not an error, for a bad base.
            _require_dir(resolved)
            matches = resolved.rglob(pattern) if recursive else resolved.glob(pattern)
            return sorted(matches)

        return self._recorder.run("find", resolved, action, [])

    def stat(self, path: PathLike) -> Optional[FileInfo]:
        resolved = resolve_path(self._root, path)

        def action() -> FileInfo:
            info = os.stat(resolved)
            return FileInfo(
                size=info.st_size,
                modified=datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
                is_file=stat_module.S_ISREG(info.st_mode),
                is_dir=stat_module.S_ISDIR(info.st_mode),
                is_symlink=resolved.is_symlink(),
            )

        return self._recorder.run("stat", resolved, action, None)

    # Mutation

    def make_dir(self, path: PathLike, parents: bool = True, exist_ok: bool = True) -> bool:
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            resolved.mkdir(parents=parents, exist_ok=exist_ok)
            return True

        return self._recorder.run("make_dir", resolved, action, False)

    def remove_file(self, path: PathLike) -> bool:
        """Remove a file or symlink; never removes a directory."""
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            if stat_module.S_ISDIR(os.lstat(resolved).st_mode):
                raise IsADirectoryError(errno.EISDIR, "is a directory", str(resolved))
            resolved.unlink()
            return True

        return self._recorder.run("remove_file", resolved, action, False)

    def remove_dir(self, path: PathLike, recursive: bool = False) -> bool:
        """Remove an empty directory, or a whole tree when `recursive` is true."""
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            if recursive:
                shutil.rmtree(resolved)
            else:
                resolved.rmdir()
            return True

        return self._recorder.run("remove_dir", resolved, action, False)

    def copy(
        self,
        source: PathLike,
        destination: PathLike,
        overwrite: bool = False,
        recursive: bool = False,
    ) -> bool:
        """Copy a file, or a directory tree when `recursive` is true."""
        src = resolve_path(self._root, source)
        dst = resolve_path(self._root, destination)

        def action() -> bool:
            if os.path.isdir(src):
                if not recursive:
                    raise IsADirectoryError(errno.EISDIR, "is a directory", str(src))
                _reject_nesting(src, dst)
                shutil.copytree(src, dst, dirs_exist_ok=overwrite)
            elif os.path.isdir(dst):
                raise IsADirectoryError(errno.EISDIR, "is a directory", str(dst))
            elif overwrite:
                shutil.copy2(src, dst)
            else:
                # Exclusive creation avoids a check-then-write race.
                with open(src, "rb") as reader, open(dst, "xb") as writer:
                    try:
                        shutil.copyfileobj(reader, writer)
                    except BaseException:
                        writer.close()
                        os.unlink(dst)
                        raise
                shutil.copystat(src, dst)
            return True

        return self._recorder.run("copy", src, action, False, target=dst)

    def move(self, source: PathLike, destination: PathLike, overwrite: bool = False) -> bool:
        """Move a file or directory to `destination`, which is never treated as a parent folder."""
        src = resolve_path(self._root, source)
        dst = resolve_path(self._root, destination)

        def action() -> bool:
            os.lstat(src)
            if os.path.lexists(dst):
                if not overwrite:
                    raise FileExistsError(errno.EEXIST, "destination exists", str(dst))
                if os.path.isdir(dst) and not os.path.islink(dst):
                    raise IsADirectoryError(errno.EISDIR, "is a directory", str(dst))
            _reject_nesting(src, dst)
            try:
                os.replace(src, dst)
            except OSError as exc:
                if exc.errno != errno.EXDEV:
                    raise
                if os.path.lexists(dst):
                    os.unlink(dst)
                shutil.move(src, dst)
            return True

        return self._recorder.run("move", src, action, False, target=dst)

    def _predicate(self, operation: str, path: PathLike, check: Any) -> bool:
        resolved = resolve_path(self._root, path)
        # False is a normal answer, so a predicate never reports to Livy.
        return self._recorder.run(operation, resolved, lambda: check(resolved), False, log=False)
