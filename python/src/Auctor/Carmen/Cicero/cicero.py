## @file python/src/Auctor/Carmen/Cicero/cicero.py
## @ingroup python_cicero
## @brief All-or-nothing filesystem reads with operation history.

from __future__ import annotations

import codecs
import json
import os
import stat
from pathlib import Path
from typing import Any, Mapping, Optional

from Auctor.Carmen._contract import PathLike, resolve_path, validate_root
from Auctor.Carmen.Herodotus import OperationHistory, OperationRecord
from Auctor.Carmen.Herodotus._recording import OperationFailed, Recorder
from Auctor.Carmen.Herodotus.history import OperationOutcome
from Auctor.Livy import Category, Livy
from Auctor.Runtime import get_auctor_environment
from Auctor.Scriptor.Lines import LineReader


def _check_count(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int")
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def _check_limit(max_bytes: Optional[int]) -> None:
    if max_bytes is not None:
        _check_count(max_bytes, "max_bytes")


def _check_codec(encoding: object, errors: object) -> None:
    if not isinstance(encoding, str):
        raise TypeError("encoding must be a str")
    if not isinstance(errors, str):
        raise TypeError("errors must be a str")
    codecs.lookup(encoding)  # unknown names raise LookupError: a programming error
    codecs.lookup_error(errors)


## @class Cicero
## @ingroup python_cicero
class Cicero:
    """Read files all-or-nothing, recording completed operations and expected failures.

    Expected filesystem and decoding failures are recorded and return `None`
    or the caller's `default`. Text is decoded without newline translation.
    `root` is path context, not authorization. Path, count, and codec validation
    raises `TypeError` or `ValueError` for invalid inputs and `LookupError` for
    unknown encodings or error handlers, before an operation is recorded.
    Config-specific validation may instead be recorded as a failure; unexpected
    exceptions may propagate: for example, a path containing a null character
    raises `ValueError`, and a document nested beyond Python's recursion limit
    raises `RecursionError`.
    """

    ## @ingroup python_cicero
    def __init__(
        self,
        root: Optional[PathLike] = None,
        history: Optional[OperationHistory] = None,
        livy: Optional[Livy | Category] = None,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        """Initialize a reader with optional path, history, logging and codec defaults.

        Codec defaults come from `environment` or the Auctor environment.
        Invalid root, history, logging or codec settings raise `TypeError` or
        `ValueError`; unknown codecs or error handlers raise `LookupError`.
        """
        settings: Mapping[str, Any] = (
            dict(environment) if environment is not None else get_auctor_environment("Carmen.Cicero")
        )
        self._root = validate_root(root)
        self._encoding = settings.get("ENCODING", "utf-8") if encoding is None else encoding
        self._errors = settings.get("ERRORS", "strict") if errors is None else errors
        _check_codec(self._encoding, self._errors)
        self._recorder = Recorder("Cicero", history, livy)

    ## @brief Return the operation history used by this reader.
    ## @ingroup python_cicero
    @property
    def history(self) -> OperationHistory:
        """Return the `OperationHistory` used to record this reader's operations."""
        return self._recorder.history

    ## @brief Return a snapshot of recorded read operations.
    ## @ingroup python_cicero
    def get_history(self) -> tuple[OperationRecord, ...]:
        """Return a snapshot of recorded operations, empty when none exist."""
        return self.history.entries()

    ## @brief Return the most recently recorded read operation, if any.
    ## @ingroup python_cicero
    def get_last_operation(self) -> Optional[OperationRecord]:
        """Return the latest operation record, or `None` when none exists."""
        return self.history.last()

    ## @ingroup python_cicero
    def read_text(
        self,
        path: PathLike,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
    ) -> Optional[str]:
        """Return the decoded file, including `""` for an empty file.

        Return `None` after an expected read or decoding failure, including a
        file exceeding `max_bytes`; oversized content is never truncated.
        See `Cicero` for argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> str:
            return _read_all(resolved, max_bytes).decode(enc, err)

        return self._recorder.run("read_text", resolved, action, None)

    ## @ingroup python_cicero
    def open_lines(
        self,
        path: PathLike,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
        keepends: bool = True,
    ) -> Optional[LineReader]:
        """Read the whole file and return a `LineReader`, or `None` after an expected failure.

        The read is recorded as one operation; an empty file gives an exhausted
        reader. `keepends` controls whether line endings are retained and must
        be a bool, otherwise `TypeError` is raised. See `Cicero` for other
        argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)
        if not isinstance(keepends, bool):
            raise TypeError("keepends must be a bool")
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> LineReader:
            return LineReader(_read_all(resolved, max_bytes).decode(enc, err), keepends=keepends)

        return self._recorder.run("open_lines", resolved, action, None)

    ## @ingroup python_cicero
    def read_bytes(self, path: PathLike, max_bytes: Optional[int] = None) -> Optional[bytes]:
        """Return the file's bytes, including `b""` for an empty file.

        Return `None` after an expected read failure, including a file exceeding
        `max_bytes`; oversized content is never truncated. See `Cicero` for
        argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)

        return self._recorder.run("read_bytes", resolved, lambda: _read_all(resolved, max_bytes), None)

    ## @ingroup python_cicero
    def read_chunk(self, path: PathLike, offset: int, size: int) -> Optional[bytes]:
        """Return up to `size` bytes from `offset`, or `None` after an expected read failure.

        An offset at or past the end, or a zero size, returns `b""`. See
        `Cicero` for argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_count(offset, "offset")
        _check_count(size, "size")

        def action() -> bytes:
            with _open_regular(resolved) as stream:
                stream.seek(offset)
                return stream.read(size)

        return self._recorder.run("read_chunk", resolved, action, None)

    ## @ingroup python_cicero
    def read_json(
        self,
        path: PathLike,
        strict: bool = False,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
        default: Any = None,
    ) -> Any:
        """Return the parsed JSON value, or `default` after an expected read or parse failure.

        A successful JSON `null` also returns `None`. Strict mode rejects the
        named constants `NaN`, `Infinity`, and `-Infinity`, but a numeric
        exponent may overflow to infinity. A non-bool `strict` raises
        `TypeError`; see `Cicero` for other validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        if not isinstance(strict, bool):
            raise TypeError("strict must be a bool")
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> Any:
            text = _read_all(resolved, max_bytes).decode(enc, err)
            try:
                from Auctor.Scriptor.JSON import parse_json

                return parse_json(text, strict=strict)
            except (json.JSONDecodeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc

        value = self._recorder.run("read_json", resolved, action, default)
        return value

    ## @ingroup python_cicero
    def read_json_lines(
        self,
        path: PathLike,
        strict: bool = False,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
        default: Optional[list[Any]] = None,
    ) -> Optional[list[Any]]:
        """Return parsed JSON Lines values, or `default` after an expected read or parse failure.

        Blank lines are ignored. Strict mode rejects the named constants `NaN`,
        `Infinity`, and `-Infinity`, but a numeric exponent may overflow to
        infinity. A non-bool `strict` raises `TypeError`; see `Cicero` for other
        validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        if not isinstance(strict, bool):
            raise TypeError("strict must be a bool")
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> list[Any]:
            text = _read_all(resolved, max_bytes).decode(enc, err)
            try:
                from Auctor.Scriptor.JSON import parse_json_lines

                return parse_json_lines(text, strict=strict)
            except (json.JSONDecodeError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc

        return self._recorder.run("read_json_lines", resolved, action, default)

    ## @ingroup python_cicero
    def read_yaml(
        self,
        path: PathLike,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
        default: Any = None,
    ) -> Any:
        """Return the parsed YAML value, or `default` after an expected read or parse failure.

        A missing YAML dependency also returns `default`. See `Cicero` for
        argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> Any:
            text = _read_all(resolved, max_bytes).decode(enc, err)
            try:
                from Auctor.Scriptor.YAML import parse_yaml

                return parse_yaml(text)
            except (ImportError, ValueError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc

        return self._recorder.run("read_yaml", resolved, action, default)

    ## @ingroup python_cicero
    def read_xml(
        self,
        path: PathLike,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
        default: Any = None,
    ) -> Any:
        """Return the parsed XML value, or `default` after an expected read or parse failure.

        See `Cicero` for argument validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> Any:
            text = _read_all(resolved, max_bytes).decode(enc, err)
            try:
                from Auctor.Scriptor.XML import parse_xml

                return parse_xml(text)
            except ValueError as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc

        return self._recorder.run("read_xml", resolved, action, default)

    ## @ingroup python_cicero
    def read_config_value(
        self,
        path: PathLike,
        key: str,
        section: Optional[str] = None,
        default: Any = None,
        format_hint: Optional[str] = None,
        *,
        encoding: Optional[str] = None,
        errors: Optional[str] = None,
        max_bytes: Optional[int] = None,
    ) -> Any:
        """Return a JSON, INI or ENV config value without modifying the source.

        Return `default` for a missing key or an expected read or config failure;
        a missing key is recorded as a success. Config-specific `TypeError` and
        `ValueError`, including a missing INI `section`, are recorded failures.
        Malformed INI may raise `configparser.Error`, which propagates. See
        `Cicero` for path, limit, and codec validation exceptions.
        """
        resolved = resolve_path(self._root, path)
        _check_limit(max_bytes)
        enc = self._encoding if encoding is None else encoding
        err = self._errors if errors is None else errors
        _check_codec(enc, err)

        def action() -> Any:
            text = _read_all(resolved, max_bytes).decode(enc, err)
            try:
                from Auctor.Scriptor import ScriptorError
                from Auctor.Scriptor.Config import get_value

                return get_value(
                    text,
                    key,
                    section=section,
                    default=default,
                    format_hint=format_hint,
                    filename=str(resolved),
                )
            except (ScriptorError, ValueError, json.JSONDecodeError, KeyError, TypeError) as exc:
                raise OperationFailed(
                    OperationOutcome.INVALID_CONTENT,
                    f"{type(exc).__name__}: {exc}",
                ) from exc

        return self._recorder.run("read_config_value", resolved, action, default)


def _read_all(path: Path, max_bytes: Optional[int]) -> bytes:
    with _open_regular(path) as stream:
        if max_bytes is None:
            return stream.read()
        # One extra byte detects an oversize file without trusting stat.
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise OperationFailed(OperationOutcome.TOO_LARGE, f"file is larger than max_bytes ({max_bytes})")
    return data


def _open_regular(path: Path):
    """Open a regular file without blocking on a FIFO or device."""
    file_stat = os.stat(path)
    if not stat.S_ISREG(file_stat.st_mode):
        raise OperationFailed(OperationOutcome.WRONG_TYPE, "path is not a regular file")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        opened_stat = os.fstat(descriptor)
        if not stat.S_ISREG(opened_stat.st_mode):
            raise OperationFailed(OperationOutcome.WRONG_TYPE, "path is not a regular file")
        return os.fdopen(descriptor, "rb")
    except BaseException:
        os.close(descriptor)
        raise
