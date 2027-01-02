## @file python/src/Auctor/Livy/livy.py
## @ingroup python_livy
## @brief Logging and last-failure tracking for Auctor.

from __future__ import annotations

import atexit
import logging
import os
import threading
import traceback
import warnings
import weakref
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union

from .category import Category
from .failure import Failure

## @brief Accepted input types for the Livy log path.
## @ingroup python_livy
PathLike = Union[str, "os.PathLike[str]"]

## @brief Default filename used for Livy log output.
## @ingroup python_livy
DEFAULT_LOG_FILENAME = "livy.log"
_FORMAT = "%(asctime)s [%(levelname)s] [%(category)s] %(message)s"

_registry: "weakref.WeakSet[Livy]" = weakref.WeakSet()
_registry_lock = threading.Lock()
_implicit_warned = False


## @class Livy
## @ingroup python_livy
class Livy:
    """A logging/accounting context with instance-specific last-failure state.

    Construction raises `ValueError` for an empty or non-string name and
    `TypeError` if `enable_logging` is not a bool. The path is not checked until
    the log is opened.

    Logging before `initialize()` opens the log implicitly and warns with
    `RuntimeWarning` the first time in a process; an invalid path then raises as
    it does from `initialize()`.
    """

    ## @ingroup python_livy
    def __init__(
        self,
        name: str = "Auctor",
        path: Optional[PathLike] = None,
        *,
        enable_logging: bool = True,
    ) -> None:
        if not isinstance(name, str) or not name:
            raise ValueError("Livy name must be a non-empty string")
        if not isinstance(enable_logging, bool):
            raise TypeError("enable_logging must be a bool")
        self.name = name
        self._path = path
        self._enable_logging = enable_logging
        self._lock = threading.RLock()
        self._logger: Optional[logging.Logger] = None
        self._handler: Optional[logging.Handler] = None
        self._categories: dict[str, Category] = {}
        self._last_failure: Optional[Failure] = None
        self._category_failures: dict[str, Failure] = {}
        self._log_file: Optional[Path] = None

    # Lifecycle

    ## @ingroup python_livy
    def initialize(self, path: Optional[PathLike] = None) -> bool:
        """Open log output, returning `True` on success or when logging is disabled.

        Return `False` and record a failure if opening the log raises `OSError`.
        A path of the wrong type raises `TypeError`, and one containing a null
        character raises `ValueError`. Repeated calls leave an existing handler in place.
        """
        with self._lock:
            if not self._enable_logging:
                return True
            if self._logger is not None:
                return True
            target = path if path is not None else self._path
            try:
                log_file = self._resolve_log_file(target)
                log_file.parent.mkdir(parents=True, exist_ok=True)
                handler = logging.FileHandler(log_file, encoding="utf-8")
            except OSError as e:
                self._record_failure("ERROR", f"Livy initialization failed: {e}", None, e)
                return False
            handler.setFormatter(logging.Formatter(_FORMAT))
            # Unique, non-propagating logger so instances never share state.
            logger = logging.Logger(f"Auctor.Livy.{self.name}.{id(self)}", logging.DEBUG)
            logger.addHandler(handler)
            logger.propagate = False
            self._logger, self._handler, self._log_file = logger, handler, log_file
            with _registry_lock:
                _registry.add(self)
            return True

    ## @ingroup python_livy
    def shutdown(self) -> None:
        """Flush and close log output; record `OSError` failures and allow repeated calls."""
        with self._lock:
            handler, self._handler, self._logger = self._handler, None, None
            if handler is not None:
                try:
                    handler.flush()
                    handler.close()
                except OSError as e:
                    self._record_failure("ERROR", f"Livy shutdown failed: {e}", None, e)
            with _registry_lock:
                _registry.discard(self)

    ## @ingroup python_livy
    def is_initialized(self) -> bool:
        """Return `True` after a log handler is open, otherwise `False`."""
        return self._logger is not None

    ## @brief Return whether Livy logging is enabled.
    ## @ingroup python_livy
    @property
    def logging_enabled(self) -> bool:
        """Return whether log output is enabled, regardless of initialization state."""
        return self._enable_logging

    ## @ingroup python_livy
    def set_logging_enabled(self, enabled: bool) -> None:
        """Enable or disable output; disabling closes an active handler.

        Raise `TypeError` unless `enabled` is a bool; handler errors can propagate.
        """
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a bool")
        with self._lock:
            if enabled:
                self._enable_logging = True
                return
            self._enable_logging = False
            handler, self._handler, self._logger = self._handler, None, None
            if handler is not None:
                handler.flush()
                handler.close()
            with _registry_lock:
                _registry.discard(self)

    ## @ingroup python_livy
    @property
    def log_file(self) -> Optional[Path]:
        """Return the last successfully opened log path, or `None` before one is opened."""
        return self._log_file

    # Logging

    ## @ingroup python_livy
    def info(self, message: str, **context: Any) -> None:
        """Log an informational message with optional context."""
        self._log(logging.INFO, message, None, context)

    ## @brief Log a debug message.
    ## @ingroup python_livy
    def debug(self, message: str, **context: Any) -> None:
        """Log a debug message with optional context."""
        self._log(logging.DEBUG, message, None, context)

    ## @brief Log a warning message.
    ## @ingroup python_livy
    def warning(self, message: str, **context: Any) -> None:
        """Log a warning with optional context."""
        self._log(logging.WARNING, message, None, context)

    ## @ingroup python_livy
    def error(self, message: str, **context: Any) -> None:
        """Log an error and update this instance's last-failure state."""
        self._log(logging.ERROR, message, None, context)

    ## @ingroup python_livy
    def exception(self, exc: BaseException, message: str = "", **context: Any) -> None:
        """Log an exception traceback and update last-failure state."""
        self._log_exception(exc, message, None, context)

    # Categories and diagnostics

    ## @brief Create a named logging category for this Livy instance.
    ## @ingroup python_livy
    def create_category(self, name: str) -> Category:
        """Return the cached category for `name`, creating it if needed.

        Raise `ValueError` if `name` is empty or not a string.
        """
        if not isinstance(name, str) or not name:
            raise ValueError("Category name must be a non-empty string")
        with self._lock:
            category = self._categories.get(name)
            if category is None:
                category = self._categories[name] = Category(self, name)
            return category

    ## @brief Return the most recent failure, optionally for one category.
    ## @ingroup python_livy
    def get_last_failure(self, category: Optional[str] = None) -> Optional[Failure]:
        """Return the last instance or named-category failure, or `None` if absent."""
        with self._lock:
            if category is not None:
                return self._category_failures.get(category)
            return self._last_failure

    # Internals

    @staticmethod
    def _resolve_log_file(path: Optional[PathLike]) -> Path:
        base = Path(path) if path is not None else Path.cwd()
        if base.is_dir() or base.suffix == "":
            return base / DEFAULT_LOG_FILENAME
        return base

    def _ensure_initialized(self) -> Optional[logging.Logger]:
        global _implicit_warned
        if self._logger is None:
            if not self._enable_logging:
                return None
            with _registry_lock:
                first = not _implicit_warned
                _implicit_warned = True
            if first:
                warnings.warn(
                    "Livy used without explicit initialization; call initialize() for deterministic lifecycle control.",
                    RuntimeWarning,
                    stacklevel=4,
                )
            self.initialize()
        return self._logger

    def _record_failure(
        self, level: str, message: str, category: Optional[str], exc: Optional[BaseException]
    ) -> Failure:
        detail = None
        if exc is not None:
            detail = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        failure = Failure(
            level=level,
            message=message,
            category=category,
            timestamp=datetime.now(timezone.utc).isoformat(),
            exception=detail,
        )
        with self._lock:
            self._last_failure = failure
            if category is not None:
                self._category_failures[category] = failure
        return failure

    @staticmethod
    def _format(message: str, context: dict[str, Any]) -> str:
        if not context:
            return message
        return message + " " + " ".join(f"{k}={v!r}" for k, v in context.items())

    def _emit(self, level: int, text: str, category: Optional[str], exc_text: Optional[str]) -> None:
        with self._lock:
            logger = self._ensure_initialized()
            if logger is None:
                return
            if exc_text:
                text = f"{text}\n{exc_text}".rstrip()
            logger.log(level, text, extra={"category": category or "-"})

    def _log(self, level: int, message: str, category: Optional[str], context: dict[str, Any]) -> None:
        text = self._format(message, context)
        if level >= logging.ERROR:
            self._record_failure(logging.getLevelName(level), text, category, None)
        self._emit(level, text, category, None)

    def _log_exception(
        self, exc: BaseException, message: str, category: Optional[str], context: dict[str, Any]
    ) -> None:
        text = self._format(message or f"{type(exc).__name__}: {exc}", context)
        failure = self._record_failure("EXCEPTION", text, category, exc)
        self._emit(logging.ERROR, text, category, failure.exception)

    def __enter__(self) -> "Livy":
        self.initialize()
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.shutdown()


## @ingroup python_livy
def shutdown_all() -> None:
    """Shut down every active Livy instance."""
    with _registry_lock:
        instances = list(_registry)
    for livy in instances:
        livy.shutdown()


atexit.register(shutdown_all)
