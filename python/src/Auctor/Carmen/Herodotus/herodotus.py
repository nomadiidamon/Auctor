## @file python/src/Auctor/Carmen/Herodotus/herodotus.py
## @ingroup python_herodotus
## @brief Filesystem discovery and mutation with operation history.

from __future__ import annotations

import contextlib
import errno
import os
import secrets
import shutil
import stat as stat_module
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional

from Auctor.Carmen._contract import PathLike, resolve_path, validate_root
from Auctor.Livy import Category, Livy
from Auctor.Runtime import get_auctor_environment

from ._recording import OperationFailed, Recorder
from .history import OperationHistory, OperationOutcome, OperationRecord
from .lock import FileLock


## @class FileInfo
## @ingroup python_herodotus
@dataclass(frozen=True)
class FileInfo:
    """Basic facts about a filesystem entry."""

    ## @brief Entry size in bytes.
    ## @var size
    ## @ingroup python_herodotus
    size: int
    ## @brief Entry modification time in ISO 8601 format.
    ## @var modified
    ## @ingroup python_herodotus
    modified: str
    ## @brief Whether the entry is a file.
    ## @var is_file
    ## @ingroup python_herodotus
    is_file: bool
    ## @brief Whether the entry is a directory.
    ## @var is_dir
    ## @ingroup python_herodotus
    is_dir: bool
    ## @brief Whether the entry is a symbolic link.
    ## @var is_symlink
    ## @ingroup python_herodotus
    is_symlink: bool

    ## @brief Return this filesystem entry as a plain dictionary.
    ## @ingroup python_herodotus
    def to_dict(self) -> dict[str, Any]:
        """Return the entry's five fields as a new dictionary."""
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


## @class Herodotus
## @ingroup python_herodotus
class Herodotus:
    """Filesystem discovery and mutation, with a history of every attempt.

    `root` is path context (`root / path`), not authorization: absolute paths
    replace it and `..` is allowed. Expected failures return `False`, `None`,
    or an empty list; invalid arguments raise `TypeError` or `ValueError`.
    Except for `exists` and the `is_*` predicates, which return `False`, a path
    containing a null character raises `ValueError`.
    """

    ## @ingroup python_herodotus
    def __init__(
        self,
        root: Optional[PathLike] = None,
        history: Optional[OperationHistory] = None,
        livy: Optional[Livy | Category] = None,
        lock: Optional[bool] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        """Initialize path context, history, logging and optional locking.

        Invalid root, history, livy or lock types raise `TypeError`; an empty
        root string raises `ValueError`. `environment` supplies only `LOCK`:
        without `history`, the history limit comes from the Auctor environment,
        where an invalid `MAX_HISTORY` raises `TypeError` or `ValueError`.
        """
        self._root = validate_root(root)
        settings = dict(environment) if environment is not None else get_auctor_environment("Carmen.Herodotus")
        self._lock = settings.get("LOCK", False) if lock is None else lock
        if not isinstance(self._lock, bool):
            raise TypeError("lock must be a bool")
        self._recorder = Recorder("Herodotus", history, livy)

    ## @brief Return the operation history used by this filesystem utility.
    ## @ingroup python_herodotus
    @property
    def history(self) -> OperationHistory:
        """Return the operation history used by this instance."""
        return self._recorder.history

    ## @brief Return a snapshot of recorded filesystem operations.
    ## @ingroup python_herodotus
    def get_history(self) -> tuple[OperationRecord, ...]:
        """Return a snapshot of retained operations, oldest first."""
        return self.history.entries()

    ## @brief Return the most recently recorded filesystem operation, if any.
    ## @ingroup python_herodotus
    def get_last_operation(self) -> Optional[OperationRecord]:
        """Return the latest retained operation, or `None` if history is empty."""
        return self.history.last()

    ## @brief Remove all recorded filesystem operations.
    ## @ingroup python_herodotus
    def clear_history(self) -> None:
        """Remove retained operations without resetting their sequence numbers."""
        self.history.clear()

    # Discovery

    ## @brief Return whether a path exists, following symlinks.
    ## @ingroup python_herodotus
    def exists(self, path: PathLike) -> bool:
        """Return whether the path exists; broken symlinks and expected failures return `False`.

        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
        return self._predicate("exists", path, lambda p: p.exists())

    ## @brief Return whether a path refers to a file.
    ## @ingroup python_herodotus
    def is_file(self, path: PathLike) -> bool:
        """Return whether the path refers to a file; expected failures return `False`.

        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
        return self._predicate("is_file", path, lambda p: p.is_file())

    ## @brief Return whether a path refers to a directory.
    ## @ingroup python_herodotus
    def is_dir(self, path: PathLike) -> bool:
        """Return whether the path refers to a directory; expected failures return `False`.

        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
        return self._predicate("is_dir", path, lambda p: p.is_dir())

    ## @brief Return whether a path is a symbolic link.
    ## @ingroup python_herodotus
    def is_symlink(self, path: PathLike) -> bool:
        """Return whether the path is a symlink; expected failures return `False`.

        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
        return self._predicate("is_symlink", path, lambda p: p.is_symlink())

    ## @ingroup python_herodotus
    def list_dir(self, path: PathLike) -> list[Path]:
        """Return sorted direct entries of a directory.

        Return an empty list after expected filesystem failures. Invalid path
        types raise `TypeError` and empty paths raise `ValueError`.
        """
        resolved = resolve_path(self._root, path)

        def action() -> list[Path]:
            return sorted(resolved.iterdir())

        return self._recorder.run("list_dir", resolved, action, [])

    ## @ingroup python_herodotus
    def find(self, path: PathLike, pattern: str = "*", recursive: bool = True) -> list[Path]:
        """Return sorted glob matches beneath a directory.

        Return an empty list after expected discovery failures. Raise
        `TypeError` for a non-string `pattern`, `ValueError` for an empty or
        absolute pattern, or path validation errors documented by Herodotus.
        On Windows, a pattern with only a drive or only a leading separator
        raises `NotImplementedError`. Other patterns that `pathlib` rejects may
        raise its exception.
        """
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

    ## @brief Return file metadata, or None when the operation fails.
    ## @ingroup python_herodotus
    def stat(self, path: PathLike) -> Optional[FileInfo]:
        """Return metadata for the path, or `None` on an expected failure.

        Metadata follows symlinks, while `is_symlink` describes the path itself.
        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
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

    ## @brief Create a directory, optionally creating missing parents.
    ## @ingroup python_herodotus
    def make_dir(self, path: PathLike, parents: bool = True, exist_ok: bool = True) -> bool:
        """Create a directory and return `True`, or `False` on an expected failure.

        `parents` permits missing parents; `exist_ok` permits an existing directory.
        An invalid path type raises `TypeError`; an empty path raises `ValueError`.
        """
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            resolved.mkdir(parents=parents, exist_ok=exist_ok)
            return True

        return self._recorder.run("make_dir", resolved, action, False)

    ## @ingroup python_herodotus
    def remove_file(self, path: PathLike) -> bool:
        """Remove a file or symlink and return whether removal succeeded.

        Directories are never removed. Expected filesystem failures return
        `False`; invalid path types raise `TypeError` and empty paths raise
        `ValueError`.
        """
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            if stat_module.S_ISDIR(os.lstat(resolved).st_mode):
                raise IsADirectoryError(errno.EISDIR, "is a directory", str(resolved))
            resolved.unlink()
            return True

        return self._recorder.run("remove_file", resolved, action, False)

    ## @ingroup python_herodotus
    def remove_dir(self, path: PathLike, recursive: bool = False) -> bool:
        """Remove a directory and return whether removal succeeded.

        With `recursive=False`, only an empty directory is removed. With
        `recursive=True`, remove it and all contents. Expected filesystem
        failures return `False`; invalid arguments raise `TypeError` or
        `ValueError` as documented by Herodotus.
        """
        resolved = resolve_path(self._root, path)

        def action() -> bool:
            if recursive:
                shutil.rmtree(resolved)
            else:
                resolved.rmdir()
            return True

        return self._recorder.run("remove_dir", resolved, action, False)

    ## @ingroup python_herodotus
    def copy(
        self,
        source: PathLike,
        destination: PathLike,
        overwrite: bool = False,
        recursive: bool = False,
    ) -> bool:
        """Copy a file or, with `recursive=True`, a directory tree.

        Return `True` on success and `False` after an expected filesystem
        failure. Invalid source or destination types raise `TypeError`;
        invalid source/destination paths raise `ValueError`.
        """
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
                if os.path.lexists(dst) and not os.path.isfile(dst):
                    raise IsADirectoryError(errno.EISDIR, "is a directory", str(dst))
                dst.parent.mkdir(parents=True, exist_ok=True)
                temp = dst.with_name(f".{dst.name}.{secrets.token_hex(6)}.tmp")
                try:
                    shutil.copy2(src, temp)
                    os.replace(temp, dst)
                finally:
                    with contextlib.suppress(FileNotFoundError):
                        os.unlink(temp)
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

    ## @ingroup python_herodotus
    def move(self, source: PathLike, destination: PathLike, overwrite: bool = False) -> bool:
        """Move a source to `destination` and return whether it succeeded.

        Return `True` on success and `False` after an expected filesystem
        failure. Invalid source/destination types raise `TypeError`; invalid
        paths raise `ValueError`. With locking enabled and `overwrite=False`,
        wait without a timeout for the destination's sidecar lock.
        """
        src = resolve_path(self._root, source)
        dst = resolve_path(self._root, destination)

        def action() -> bool:
            with self._operation_lock(dst if not overwrite else None):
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
                    if os.path.isdir(src):
                        shutil.move(src, dst)
                    else:
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        temp = dst.with_name(f".{dst.name}.{secrets.token_hex(6)}.tmp")
                        try:
                            shutil.copy2(src, temp)
                            os.replace(temp, dst)
                            src.unlink()
                        finally:
                            with contextlib.suppress(FileNotFoundError):
                                os.unlink(temp)
            return True

        return self._recorder.run("move", src, action, False, target=dst)

    ## @ingroup python_herodotus
    def is_within(self, root: PathLike, path: PathLike) -> bool:
        """Return whether a resolved path is beneath `root`.

        This checks a path relationship; it does not provide sandboxing or
        authorization. Raise `TypeError` for an invalid root or path type, and
        `ValueError` if `root` is `None` or either path is empty.
        """
        base = validate_root(root)
        candidate = resolve_path(base, path)
        if base is None:
            raise ValueError("root must not be None")
        try:
            candidate.resolve(strict=False).relative_to(base.resolve(strict=False))
            return True
        except (ValueError, RuntimeError):
            return False

    @contextlib.contextmanager
    def _operation_lock(self, path: Path | None):
        if not self._lock or path is None:
            yield
            return
        lock = FileLock(Path(f"{path}.lock"))
        if not lock.acquire():
            raise OperationFailed(OperationOutcome.LOCKED, "could not acquire file lock")
        try:
            yield
        finally:
            lock.release()

    def _predicate(self, operation: str, path: PathLike, check: Any) -> bool:
        resolved = resolve_path(self._root, path)
        # False is a normal answer, so a predicate never reports to Livy.
        return self._recorder.run(operation, resolved, lambda: check(resolved), False, log=False)
