## @file python/src/Auctor/Carmen/Ovid/ovid.py
## @ingroup python_ovid
## @brief Atomic writes, edits, and appends with operation history.

from __future__ import annotations

import codecs
import contextlib
import errno
import os
import secrets
import shutil
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Union

from Auctor.Carmen._contract import PathLike, resolve_path, validate_root
from Auctor.Carmen.Herodotus import EditReport, OperationHistory, OperationRecord
from Auctor.Carmen.Herodotus._recording import Done, OperationFailed, Recorder
from Auctor.Carmen.Herodotus.history import OperationOutcome
from Auctor.Carmen.Herodotus.lock import FileLock
from Auctor.Livy import Category, Livy
from Auctor.Runtime import get_auctor_environment

_NEWLINES = ("\n", "\r\n", "\r")
_BINARY = getattr(os, "O_BINARY", 0)

## @brief Bytes-like inputs accepted by Ovid write operations.
## @ingroup python_ovid
BytesLike = Union[bytes, bytearray, memoryview]


def _check_bool(value: object, name: str) -> None:
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool")


def _check_int(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int")


def _check_text(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a str")


def _check_data(data: object) -> bytes:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("data must be bytes, bytearray, or memoryview")
    return bytes(data)


def _check_codec(encoding: object, errors: object) -> None:
    _check_text(encoding, "encoding")
    _check_text(errors, "errors")
    assert isinstance(encoding, str) and isinstance(errors, str)  # narrowed for the type checker
    codecs.lookup(encoding)  # unknown names raise LookupError: a programming error
    codecs.lookup_error(errors)


def _check_report(report: object) -> None:
    if report is not None and not isinstance(report, EditReport):
        raise TypeError("report must be an EditReport or None")


def _check_destination(path: PathLike) -> None:
    raw = os.fspath(path)
    if isinstance(raw, str) and raw.endswith(("/", "\\")):
        raise ValueError("destination path must not end with a trailing separator")


def _write_file(path: Path, data: bytes, *, overwrite: bool, atomic: bool, create_parents: bool) -> None:
    if create_parents:
        os.makedirs(path.parent, exist_ok=True)
    if os.path.isdir(path):
        raise IsADirectoryError(errno.EISDIR, "is a directory", str(path))
    if atomic:
        _write_atomic(path, data, overwrite)
        return
    with open(path, "wb" if overwrite else "xb") as stream:
        stream.write(data)


def _write_atomic(path: Path, data: bytes, overwrite: bool) -> None:
    # Write through a symlink so the link itself survives.
    target = Path(os.path.realpath(path))
    if not overwrite and os.path.lexists(path):
        raise FileExistsError(errno.EEXIST, "destination exists", str(path))

    temp = target.with_name(f".{target.name}.{secrets.token_hex(6)}.tmp")
    # Creating with the default mode lets the umask apply to a new file.
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _BINARY, 0o666)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            with contextlib.suppress(FileNotFoundError):
                shutil.copymode(target, temp)
            os.replace(temp, target)
        else:
            # A hard link fails if the destination appeared meanwhile; a rename would not.
            os.link(temp, target)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temp)


def _read_bytes(path: Path) -> bytes:
    with open(path, "rb") as stream:
        return stream.read()


## @class Ovid
## @ingroup python_ovid
class Ovid:
    """Write and edit files, recording completed operations and expected failures.

    File operations return `True` on success and `False` on expected filesystem,
    encoding, or other documented failures; these results are recorded in history.
    Arguments checked by the wrapper raise `TypeError` or `ValueError` when
    invalid, and unknown codecs or error handlers raise `LookupError`. Paths
    must be nonempty strings or path-like objects and destination strings must
    not end in a separator. Serialization and config processing can instead
    convert `TypeError` or `ValueError` into recorded failures. Unexpected
    exceptions may propagate: for example, a path containing a null character
    raises `ValueError`, and data nested beyond Python's recursion limit raises
    `RecursionError`. By default a write goes through a temporary file
    in the destination directory and replaces the destination only once fully
    written, so an existing file is never left half-written. Text is encoded
    without newline translation. `root` is path context, not authorization.

    Appends and `truncate` work in place and are not atomic. Optional advisory
    sidecar locking covers appends, truncation, and read-modify-write edits;
    ordinary writes do not acquire that lock.
    Permission bits of an existing file are kept on replace; ownership is not.
    """

    ## @ingroup python_ovid
    def __init__(
        self,
        root: Optional[PathLike] = None,
        history: Optional[OperationHistory] = None,
        livy: Optional[Livy | Category] = None,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        atomic: Optional[bool] = None,
        create_parents: Optional[bool] = None,
        lock: Optional[bool] = None,
        lock_timeout: Optional[float] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        """Initialize a writer, using explicit options over environment defaults.

        Returns `None`. Invalid root, history, logger, codec, boolean, or timeout
        types raise `TypeError`; an empty root or negative timeout raises
        `ValueError`; an unknown codec or error handler raises `LookupError`.
        """
        settings: Mapping[str, Any] = (
            dict(environment) if environment is not None else get_auctor_environment("Carmen.Ovid")
        )
        self._root = validate_root(root)
        self._encoding = settings.get("ENCODING", "utf-8") if encoding is None else encoding
        self._errors = settings.get("ERRORS", "strict") if errors is None else errors
        self._atomic = settings.get("ATOMIC", True) if atomic is None else atomic
        self._create_parents = settings.get("CREATE_PARENTS", False) if create_parents is None else create_parents
        self._lock = settings.get("LOCK", False) if lock is None else lock
        self._lock_timeout = settings.get("LOCK_TIMEOUT", 5.0) if lock_timeout is None else lock_timeout
        _check_codec(self._encoding, self._errors)
        _check_bool(self._atomic, "atomic")
        _check_bool(self._create_parents, "create_parents")
        _check_bool(self._lock, "lock")
        if self._lock_timeout is not None:
            if isinstance(self._lock_timeout, bool) or not isinstance(self._lock_timeout, (int, float)):
                raise TypeError("lock_timeout must be a number or None")
            if self._lock_timeout < 0:
                raise ValueError("lock_timeout must not be negative")
            self._lock_timeout = float(self._lock_timeout)
        self._recorder = Recorder("Ovid", history, livy)

    ## @brief Return the operation history used by this writer.
    ## @ingroup python_ovid
    @property
    def history(self) -> OperationHistory:
        """Return the shared operation history; there is no failure sentinel."""
        return self._recorder.history

    ## @brief Return a snapshot of recorded write operations.
    ## @ingroup python_ovid
    def get_history(self) -> tuple[OperationRecord, ...]:
        """Return a snapshot of recorded operations, empty when none exist."""
        return self.history.entries()

    ## @brief Return the most recently recorded write operation, if any.
    ## @ingroup python_ovid
    def get_last_operation(self) -> Optional[OperationRecord]:
        """Return the latest operation record, or `None` when history is empty."""
        return self.history.last()

    # Writing

    ## @ingroup python_ovid
    def write_text(
        self,
        path: PathLike,
        text: str,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Write `text`, returning `True`, or `False` on an expected failure.

        An existing destination fails when `overwrite=False`. Invalid path,
        text, codec, or overwrite arguments raise `TypeError` or `ValueError`;
        unknown codecs or error handlers raise `LookupError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_text(text, "text")
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_text", resolved, action, False)

    ## @brief Write bytes to a file, atomically replacing it when allowed.
    ## @ingroup python_ovid
    def write_bytes(self, path: PathLike, data: BytesLike, overwrite: bool = True) -> bool:
        """Write bytes-like `data`; return `True`, or `False` on expected failure.

        An existing destination fails when `overwrite=False`. Invalid path,
        data, or overwrite arguments raise `TypeError` or `ValueError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        payload = _check_data(data)
        _check_bool(overwrite, "overwrite")

        def action() -> bool:
            self._store(resolved, payload, overwrite)
            return True

        return self._recorder.run("write_bytes", resolved, action, False)

    ## @ingroup python_ovid
    def write_lines(
        self,
        path: PathLike,
        lines: Iterable[str],
        newline: str = "\n",
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Write joined `lines`, adding a final newline only for nonempty input.

        Return `True`, or `False` on an expected failure, including an existing
        destination when `overwrite=False`. Invalid arguments raise `TypeError`
        or `ValueError`; unknown codecs or error handlers raise `LookupError`.
        `newline` must be LF, CRLF, or CR, and `lines` must not be a string.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        if isinstance(lines, str):
            raise TypeError("lines must be an iterable of str, not a str")
        items = list(lines)
        for item in items:
            _check_text(item, "each line")
        _check_text(newline, "newline")
        if newline not in _NEWLINES:
            raise ValueError("newline must be '\\n', '\\r\\n', or '\\r'")
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)
        text = newline.join(items) + newline if items else ""

        def action() -> bool:
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_lines", resolved, action, False)

    ## @ingroup python_ovid
    def append_text(
        self,
        path: PathLike,
        text: str,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
    ) -> bool:
        """Append `text`, creating a missing file; this operation is not atomic.

        Return `True`, or `False` on an expected failure, including lock failure.
        Invalid arguments raise `TypeError` or `ValueError`; unknown codecs or
        error handlers raise `LookupError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_text(text, "text")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            with self._operation_lock(resolved):
                self._append(resolved, text.encode(enc, err))
            return True

        return self._recorder.run("append_text", resolved, action, False)

    ## @ingroup python_ovid
    def append_bytes(self, path: PathLike, data: BytesLike) -> bool:
        """Append bytes-like `data`, creating a missing file; not atomic.

        Return `True`, or `False` on an expected failure, including lock failure.
        Invalid path or data arguments raise `TypeError` or `ValueError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        payload = _check_data(data)

        def action() -> bool:
            with self._operation_lock(resolved):
                self._append(resolved, payload)
            return True

        return self._recorder.run("append_bytes", resolved, action, False)

    ## @ingroup python_ovid
    def truncate(self, path: PathLike, size: int = 0) -> bool:
        """Resize an existing file, extending it with zero bytes if needed; not atomic.

        Return `True`, or `False` on an expected failure, including a missing
        file or lock failure. Invalid path or size types raise `TypeError`;
        an invalid path or negative size raises `ValueError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_int(size, "size")
        if size < 0:
            raise ValueError("size must not be negative")

        def action() -> bool:
            with self._operation_lock(resolved):
                with open(resolved, "r+b") as stream:
                    stream.truncate(size)
            return True

        return self._recorder.run("truncate", resolved, action, False)

    ## @ingroup python_ovid
    def write_json(
        self,
        path: PathLike,
        value: Any,
        indent: Optional[int] = 2,
        sort_keys: bool = False,
        strict: bool = False,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Serialize `value` as JSON and write it using the configured atomic mode.

        Return `True`, or `False` on an expected serialization, encoding, or
        filesystem failure, including an existing destination when overwrite is
        disabled. Invalid wrapper options raise `TypeError` or `ValueError`;
        unknown codecs or error handlers raise `LookupError`. Serialization
        `TypeError` and `ValueError` are recorded failures.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        if indent is not None and (isinstance(indent, bool) or not isinstance(indent, int)):
            raise TypeError("indent must be an int or None")
        _check_bool(sort_keys, "sort_keys")
        _check_bool(strict, "strict")
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            try:
                from Auctor.Scriptor.JSON import serialize_json

                text = serialize_json(value, indent=indent, sort_keys=sort_keys, strict=strict)
            except (TypeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_json", resolved, action, False)

    ## @ingroup python_ovid
    def write_json_lines(
        self,
        path: PathLike,
        values: Iterable[Any],
        strict: bool = False,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Serialize `values` as JSON Lines using the configured atomic mode.

        Return `True`, or `False` on an expected serialization, encoding, or
        filesystem failure, including an existing destination when overwrite is
        disabled. Invalid wrapper options raise `TypeError` or `ValueError`;
        unknown codecs or error handlers raise `LookupError`. String and bytes
        inputs are not accepted as the values iterable. Serialization `TypeError`
        and `ValueError` are recorded failures.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        if isinstance(values, (str, bytes, bytearray)):
            raise TypeError("values must be an iterable")
        items = list(values)
        _check_bool(strict, "strict")
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            try:
                from Auctor.Scriptor.JSON import serialize_json_lines

                text = serialize_json_lines(items, strict=strict)
            except (TypeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_json_lines", resolved, action, False)

    ## @ingroup python_ovid
    def write_yaml(
        self,
        path: PathLike,
        value: Any,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Serialize YAML and write it using the configured atomic mode.

        Return `True`, or `False` on an expected serialization, encoding, or
        filesystem failure, including a missing YAML dependency or an existing
        destination when overwrite is disabled. Invalid wrapper options raise
        `TypeError` or `ValueError`; unknown codecs or error handlers raise
        `LookupError`. Serialization `TypeError` and `ValueError` are recorded
        failures.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            from Auctor.Scriptor import ScriptorError

            try:
                from Auctor.Scriptor.YAML import serialize_yaml

                text = serialize_yaml(value)
            except (ImportError, ScriptorError, TypeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_yaml", resolved, action, False)

    ## @ingroup python_ovid
    def write_xml(
        self,
        path: PathLike,
        value: Any,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """Serialize XML and write it using the configured atomic mode.

        Return `True`, or `False` on an expected serialization, encoding, or
        filesystem failure, including an existing destination when overwrite is
        disabled. Invalid wrapper options raise `TypeError` or `ValueError`;
        unknown codecs or error handlers raise `LookupError`. Serialization
        `TypeError` and `ValueError` are recorded failures.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_bool(overwrite, "overwrite")
        enc, err = self._codec(encoding, errors)

        def action() -> bool:
            from Auctor.Scriptor import ScriptorError

            try:
                from Auctor.Scriptor.XML import serialize_xml

                text = serialize_xml(value)
            except (ScriptorError, TypeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc
            self._store(resolved, text.encode(enc, err), overwrite)
            return True

        return self._recorder.run("write_xml", resolved, action, False)

    ## @ingroup python_ovid
    def set_config_value(
        self,
        path: PathLike,
        key: str,
        value: Any,
        section: Optional[str] = None,
        format_hint: Optional[str] = None,
    ) -> bool:
        """Set an existing config entry without rewriting unrelated text.

        Return `True`, or `False` if the key is missing, content is invalid, or
        an expected file, encoding, or lock failure occurs. Invalid path, key,
        section, or format-hint types raise `TypeError`; an invalid path raises
        `ValueError`. The format hint also accepts `ContentFormat`. Config
        processing `TypeError` and `ValueError`, including malformed content,
        are recorded failures.
        """
        return self._edit_config(path, "set_config_value", "set", key, value, section, format_hint)

    ## @ingroup python_ovid
    def add_config_entry(
        self,
        path: PathLike,
        key: str,
        value: Any,
        section: Optional[str] = None,
        format_hint: Optional[str] = None,
    ) -> bool:
        """Add a config entry without rewriting unrelated text.

        Return `True`, or `False` for an existing key, invalid content, or an
        expected file, encoding, or lock failure. Invalid path, key, section, or
        format-hint types raise `TypeError`; an invalid path raises `ValueError`.
        The format hint also accepts `ContentFormat`. Config processing
        `TypeError` and `ValueError`, including malformed content, are recorded
        failures.
        """
        return self._edit_config(path, "add_config_entry", "add", key, value, section, format_hint)

    ## @ingroup python_ovid
    def remove_config_entry(
        self,
        path: PathLike,
        key: str,
        section: Optional[str] = None,
        format_hint: Optional[str] = None,
    ) -> bool:
        """Remove a config entry without rewriting unrelated text.

        Return `True`, or `False` if the key is missing, content is invalid, or
        an expected file, encoding, or lock failure occurs. Invalid path, key,
        section, or format-hint types raise `TypeError`; an invalid path raises
        `ValueError`. The format hint also accepts `ContentFormat`. Config
        processing `TypeError` and `ValueError` are recorded failures; malformed
        INI may raise `configparser.Error`, which propagates.
        """
        return self._edit_config(path, "remove_config_entry", "remove", key, None, section, format_hint)

    # Editing

    ## @ingroup python_ovid
    def replace_text(
        self,
        path: PathLike,
        old: str,
        new: str,
        count: int = -1,
        report: Optional[EditReport] = None,
    ) -> bool:
        """Replace `old` with `new` in an existing file; `count=-1` replaces every match.

        Return `True` on success, or `False` on an expected file, encoding, or
        lock failure, or when `old` is not found (outcome `NO_MATCH`). History
        and `report` carry the replacement count on success. Invalid argument
        types raise `TypeError`; an invalid path, empty `old`, or count other
        than -1 or a positive integer raises `ValueError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_text(old, "old")
        _check_text(new, "new")
        if not old:
            raise ValueError("old must not be empty")
        _check_int(count, "count")
        if count == 0 or count < -1:
            raise ValueError("count must be -1 or a positive number")
        _check_report(report)
        enc, err = self._codec(None, None)

        def action() -> Done:
            with self._operation_lock(resolved):
                text = self._load(resolved, enc, err)
                found = text.count(old)
                if found == 0:
                    raise OperationFailed(OperationOutcome.NO_MATCH, "text to replace was not found")
                self._store(resolved, text.replace(old, new, count).encode(enc, err), True)
                return Done(True, found if count == -1 else min(count, found))

        return self._recorder.run("replace_text", resolved, action, False, report=report)

    ## @ingroup python_ovid
    def insert_text(
        self,
        path: PathLike,
        text: str,
        offset: int,
        report: Optional[EditReport] = None,
    ) -> bool:
        """Insert `text` at a character `offset` in an existing file.

        Return `True` on success, or `False` on an expected file, encoding, or
        lock failure. History and `report` carry a count of one on success.
        Invalid argument types raise `TypeError`; an invalid path, empty text,
        negative offset, offset past the end, or offset inside a CRLF pair
        raises `ValueError`.
        """
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        _check_text(text, "text")
        if not text:
            raise ValueError("text must not be empty")
        _check_int(offset, "offset")
        if offset < 0:
            raise ValueError("offset must not be negative")
        _check_report(report)
        enc, err = self._codec(None, None)

        def action() -> Done:
            with self._operation_lock(resolved):
                content = self._load(resolved, enc, err)
                if offset > len(content):
                    raise ValueError(f"offset {offset} is past the end of the content ({len(content)})")
                if 0 < offset < len(content) and content[offset - 1 : offset + 1] == "\r\n":
                    raise ValueError("offset must not split a CRLF line ending")
                edited = content[:offset] + text + content[offset:]
                self._store(resolved, edited.encode(enc, err), True)
                return Done(True, 1)

        return self._recorder.run("insert_text", resolved, action, False, report=report)

    # Internals

    def _edit_config(
        self,
        path: PathLike,
        operation: str,
        action_name: str,
        key: str,
        value: Any,
        section: Optional[str],
        format_hint: Optional[str],
    ) -> bool:
        _check_destination(path)
        resolved = resolve_path(self._root, path)
        if not isinstance(key, str):
            raise TypeError("key must be a str")
        if section is not None and not isinstance(section, str):
            raise TypeError("section must be a str or None")
        if format_hint is not None and not isinstance(format_hint, str):
            from Auctor.Scriptor import ContentFormat

            if not isinstance(format_hint, ContentFormat):
                raise TypeError("format_hint must be a str or ContentFormat")
        enc, err = self._codec(None, None)

        def action() -> bool:
            with self._operation_lock(resolved):
                text = self._load(resolved, enc, err)
                try:
                    from Auctor.Scriptor import ScriptorError
                    from Auctor.Scriptor.Config import add_entry, remove_entry, set_value

                    if action_name == "set":
                        edited = set_value(
                            text,
                            key,
                            value,
                            section=section,
                            format_hint=format_hint,
                            filename=str(resolved),
                        )
                    elif action_name == "add":
                        edited = add_entry(
                            text,
                            key,
                            value,
                            section=section,
                            format_hint=format_hint,
                            filename=str(resolved),
                        )
                    else:
                        edited = remove_entry(
                            text,
                            key,
                            section=section,
                            format_hint=format_hint,
                            filename=str(resolved),
                        )
                except KeyError as exc:
                    raise OperationFailed(OperationOutcome.NO_MATCH, f"config key was not found: {key}") from exc
                except (ScriptorError, ValueError, TypeError) as exc:
                    raise OperationFailed(
                        OperationOutcome.INVALID_CONTENT,
                        f"{type(exc).__name__}: {exc}",
                    ) from exc
                self._store(resolved, edited.encode(enc, err), True)
            return True

        return self._recorder.run(operation, resolved, action, False)

    @contextlib.contextmanager
    def _operation_lock(self, path: Path):
        if not self._lock:
            yield
            return
        lock = FileLock(Path(f"{path}.lock"), timeout=self._lock_timeout)
        if not lock.acquire():
            raise OperationFailed(OperationOutcome.LOCKED, "could not acquire file lock")
        try:
            yield
        finally:
            lock.release()

    def _codec(self, encoding: Optional[str], errors: Optional[str]) -> tuple[str, str]:
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)
        return enc, err

    def _store(self, path: Path, data: bytes, overwrite: bool) -> None:
        _write_file(path, data, overwrite=overwrite, atomic=self._atomic, create_parents=self._create_parents)

    def _append(self, path: Path, data: bytes) -> None:
        if self._create_parents:
            os.makedirs(path.parent, exist_ok=True)
        with open(path, "ab") as stream:
            stream.write(data)

    @staticmethod
    def _load(path: Path, encoding: str, errors: str) -> str:
        # A lossy decode policy would silently corrupt the file on write-back.
        decode_errors = "surrogateescape" if errors == "surrogateescape" else "strict"
        return _read_bytes(path).decode(encoding, decode_errors)
