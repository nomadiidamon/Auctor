## @file python/src/Auctor/Carmen/Herodotus/lock.py
## @ingroup python_herodotus
## @brief Advisory sidecar-file locking for filesystem operations.

from __future__ import annotations

import errno
import os
import sys
import time
from pathlib import Path
from typing import BinaryIO


## @class FileLock
## @ingroup python_herodotus
class FileLock:
    """Advisory sidecar-file lock for a target path."""

    ## @ingroup python_herodotus
    def __init__(self, path: str | os.PathLike[str], timeout: float | None = None) -> None:
        """Create a lock for the given sidecar path and default timeout in seconds.

        A non-text path or non-numeric timeout raises `TypeError`; a negative
        timeout raises `ValueError`.
        """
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
        self._stream: BinaryIO | None = None
        self._acquired = False

    ## @brief Return whether this lock is currently held.
    ## @ingroup python_herodotus
    @property
    def locked(self) -> bool:
        """Return whether this instance currently holds the lock."""
        return self._acquired

    ## @brief Return whether this lock was acquired and is still held.
    ## @ingroup python_herodotus
    @property
    def acquired(self) -> bool:
        """Return whether this instance currently holds the lock."""
        return self._acquired

    ## @brief Acquire the lock, optionally waiting up to the timeout.
    ## @ingroup python_herodotus
    def acquire(self, timeout: float | None = None) -> bool:
        """Acquire the lock, returning False if a timed wait expires.

        None uses the instance timeout; if that is also None, wait without a
        deadline. An already acquired instance returns True immediately.
        A non-numeric timeout raises `TypeError` and a negative one raises
        `ValueError`. Other locking and filesystem errors propagate.
        """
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
        stream: BinaryIO = open(self._path, "a+b")
        self._stream = stream
        try:
            if stream.tell() == 0:
                stream.seek(0)
                stream.write(b"\0")
                stream.flush()

            deadline = None if timeout is None else time.monotonic() + timeout
            contention_errors = {errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK}
            if sys.platform == "win32":
                contention_errors.add(errno.EDEADLK)
            while True:
                try:
                    if sys.platform == "win32":
                        import msvcrt

                        stream.seek(0)
                        mode = msvcrt.LK_NBLCK if timeout is not None else msvcrt.LK_LOCK
                        msvcrt.locking(stream.fileno(), mode, 1)
                    else:
                        import fcntl

                        mode = fcntl.LOCK_EX | (0 if timeout is None else fcntl.LOCK_NB)
                        fcntl.flock(stream.fileno(), mode)
                except OSError as exc:
                    if exc.errno not in contention_errors:
                        raise
                    if deadline is not None and time.monotonic() >= deadline:
                        return False
                    if deadline is None:
                        time.sleep(0.01)
                    else:
                        time.sleep(min(0.01, max(0.0, deadline - time.monotonic())))
                    continue
                self._acquired = True
                return True
        finally:
            if not self._acquired:
                stream.close()
                self._stream = None

    ## @brief Release this lock if it is held.
    ## @ingroup python_herodotus
    def release(self) -> None:
        """Release a held lock and close any open stream."""
        stream = self._stream
        if not self._acquired or stream is None:
            if stream is not None:
                stream.close()
                self._stream = None
            return
        try:
            if sys.platform == "win32":
                import msvcrt

                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
        finally:
            stream.close()
            self._stream = None
            self._acquired = False

    def __enter__(self) -> "FileLock":
        """Attempt acquisition and return this instance, even on timeout."""
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        """Release the lock when leaving the context without suppressing errors."""
        self.release()
