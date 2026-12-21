## @file python/src/Auctor/Carmen/Herodotus/lock.py
## @ingroup python_herodotus
## @brief Advisory sidecar-file locking for filesystem operations.

from __future__ import annotations

import os
import sys
import time
from pathlib import Path


## @class FileLock
## @ingroup python_herodotus
class FileLock:
    """Advisory sidecar-file lock for a target path."""

    ## @ingroup python_herodotus
    def __init__(self, path: str | os.PathLike[str], timeout: float | None = None) -> None:
        target = os.fspath(path)
        if not isinstance(target, str):
            raise TypeError("path must be a str or os.PathLike")
        if timeout is not None:
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise TypeError("timeout must be a number or None")
            if timeout < 0:
                raise ValueError("timeout must not be negative")
        self._path = Path(target)
        self._timeout = None if timeout is None else float(timeout)
        self._stream = None
        self._acquired = False

    ## @brief Return whether this lock is currently held.
    ## @ingroup python_herodotus
    @property
    def locked(self) -> bool:
        return self._acquired

    ## @brief Return a context manager that acquires and releases this lock.
    ## @ingroup python_herodotus
    @property
    def acquired(self) -> bool:
        return self._acquired

    ## @brief Acquire the lock, optionally waiting up to the timeout.
    ## @ingroup python_herodotus
    def acquire(self, timeout: float | None = None) -> bool:
        if self._acquired:
            return True
        if timeout is None:
            timeout = self._timeout
        if timeout is not None:
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise TypeError("timeout must be a number or None")
            if timeout < 0:
                raise ValueError("timeout must not be negative")
            timeout = float(timeout)

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._stream = open(self._path, "a+b")
        if self._stream.tell() == 0:
            self._stream.seek(0)
            self._stream.write(b"\0")
            self._stream.flush()

        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    self._stream.seek(0)
                    mode = msvcrt.LK_NBLCK if timeout is not None else msvcrt.LK_LOCK
                    msvcrt.locking(self._stream.fileno(), mode, 1)
                else:
                    import fcntl

                    mode = fcntl.LOCK_EX | (0 if timeout is None else fcntl.LOCK_NB)
                    fcntl.flock(self._stream.fileno(), mode)
            except (BlockingIOError, PermissionError, OSError):
                if deadline is not None and time.monotonic() >= deadline:
                    self._stream.close()
                    self._stream = None
                    return False
                if deadline is None:
                    time.sleep(0.01)
                    continue
                time.sleep(min(0.01, max(0.0, deadline - time.monotonic())))
                continue
            self._acquired = True
            return True

    ## @brief Release this lock if it is held.
    ## @ingroup python_herodotus
    def release(self) -> None:
        if not self._acquired:
            if self._stream is not None:
                self._stream.close()
                self._stream = None
            return
        try:
            if sys.platform == "win32":
                import msvcrt

                self._stream.seek(0)
                msvcrt.locking(self._stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._stream.fileno(), fcntl.LOCK_UN)
        finally:
            self._stream.close()
            self._stream = None
            self._acquired = False

    def __enter__(self) -> "FileLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, traceback) -> bool:
        self.release()
        return False
