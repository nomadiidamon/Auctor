## @file python/src/Auctor/auctor.py
## @ingroup python_auctor
## @brief Ready-wired facade combining Auctor runtime components.

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from . import Scriptor, Stylus
from .Carmen._contract import validate_root
from .Carmen.Cicero import Cicero
from .Carmen.Herodotus import Herodotus, OperationHistory
from .Carmen.Ovid import Ovid
from .environment import EnvironmentValue
from .Livy import Failure, Livy
from .Runtime import Runtime


## @class Auctor
## @ingroup python_auctor
class Auctor:
    """One ready-wired Auctor runtime for a root directory."""

    ## @ingroup python_auctor
    def __init__(
        self,
        root=None,
        log_path=None,
        name: str = "Auctor",
        environment_overrides: Mapping[str, EnvironmentValue] | None = None,
        livy: Livy | None = None,
        history: OperationHistory | None = None,
        enable_logging: bool = True,
    ) -> None:
        """Create a facade with optional root, logging, environment, and shared services.

        Invalid root, name, logging arguments, or shared services raise TypeError
        or ValueError. A malformed override mapping, key, or non-scalar value raises
        ValueError. An unusable Carmen.Herodotus.MAX_HISTORY raises TypeError or
        ValueError; other component settings are checked when first used.
        """
        if not isinstance(name, str) or not name:
            raise ValueError("name must be a non-empty string")
        if not isinstance(enable_logging, bool):
            raise TypeError("enable_logging must be a bool")
        if livy is not None and not isinstance(livy, Livy):
            raise TypeError("livy must be a Livy instance")
        if history is not None and not isinstance(history, OperationHistory):
            raise TypeError("history must be an OperationHistory instance")
        if log_path is not None and not isinstance(log_path, (str, os.PathLike)):
            raise TypeError("log_path must be a str or os.PathLike")

        self._root = validate_root(root)
        self._runtime = Runtime()
        self._runtime.initialize_auctor(environment_overrides)

        self._owns_livy = livy is None
        self._livy = livy if livy is not None else Livy(name=name, path=log_path)
        if self._owns_livy:
            self._livy.set_logging_enabled(enable_logging)

        history_environment = self._runtime.get_auctor_environment("Carmen.Herodotus")
        self._history = history if history is not None else OperationHistory(environment=history_environment)

        self._enable_logging = enable_logging
        self._started = False
        self._cicero: Cicero | None = None
        self._ovid: Ovid | None = None
        self._herodotus: Herodotus | None = None

    ## @brief Return this object's Runtime coordinator.
    ## @ingroup python_auctor
    @property
    def runtime(self) -> Runtime:
        """Return this facade's runtime coordinator."""
        return self._runtime

    ## @brief Return this object's Livy logger.
    ## @ingroup python_auctor
    @property
    def livy(self) -> Livy:
        """Return the created or injected Livy logger."""
        return self._livy

    ## @brief Return the shared operation history.
    ## @ingroup python_auctor
    @property
    def history(self) -> OperationHistory:
        """Return the created or injected shared operation history."""
        return self._history

    ## @ingroup python_auctor
    @property
    def last_failure(self) -> Failure | None:
        """Return the latest failure recorded by Livy, including shared users."""
        return self._livy.get_last_failure()

    ## @ingroup python_auctor
    @property
    def log_file(self) -> Path | None:
        """Return Livy's last initialized log path, or None before initialization."""
        return self._livy.log_file

    ## @brief Return a snapshot of the effective environment settings.
    ## @ingroup python_auctor
    @property
    def environment(self) -> Mapping[str, object]:
        """Return a read-only snapshot of the effective environment."""
        return self._runtime.get_auctor_environment()

    ## @brief Return the lazily initialized Cicero reader.
    ## @ingroup python_auctor
    @property
    def cicero(self) -> Cicero:
        """Return the Cicero reader, creating it on first access.

        Invalid Carmen.Cicero settings raise TypeError, ValueError, or LookupError.
        """
        if self._cicero is None:
            settings = self._runtime.get_auctor_environment("Carmen.Cicero")
            self._cicero = Cicero(
                root=self._root,
                history=self._history,
                livy=self._livy,
                environment=settings,
            )
        return self._cicero

    ## @brief Return the lazily initialized Ovid writer.
    ## @ingroup python_auctor
    @property
    def ovid(self) -> Ovid:
        """Return the Ovid writer, creating it on first access.

        Invalid Carmen.Ovid settings raise TypeError, ValueError, or LookupError.
        """
        if self._ovid is None:
            settings = self._runtime.get_auctor_environment("Carmen.Ovid")
            self._ovid = Ovid(
                root=self._root,
                history=self._history,
                livy=self._livy,
                environment=settings,
            )
        return self._ovid

    ## @brief Return the lazily initialized Herodotus filesystem utility.
    ## @ingroup python_auctor
    @property
    def herodotus(self) -> Herodotus:
        """Return the Herodotus filesystem utility, creating it on first access.

        Invalid Carmen.Herodotus settings raise TypeError or ValueError.
        """
        if self._herodotus is None:
            settings = self._runtime.get_auctor_environment("Carmen.Herodotus")
            self._herodotus = Herodotus(
                root=self._root,
                history=self._history,
                livy=self._livy,
                environment=settings,
            )
        return self._herodotus

    ## @brief Return the Scriptor utility namespace.
    ## @ingroup python_auctor
    @property
    def scriptor(self):
        """Return the Scriptor utility namespace."""
        return Scriptor

    ## @brief Return the Stylus utility namespace.
    ## @ingroup python_auctor
    @property
    def stylus(self):
        """Return the Stylus utility namespace."""
        return Stylus

    ## @ingroup python_auctor
    def start(self) -> bool:
        """Start this facade and return whether Livy is ready.

        The first successful call initializes Livy, including an injected one,
        when this object's logging is enabled. Repeated calls return `True`
        without restarting it. An `OSError` while opening the log returns `False`;
        an injected Livy with an invalid path can raise `TypeError` or `ValueError`.
        """
        if self._started:
            return True
        if self._enable_logging:
            if not self._livy.initialize():
                return False
        else:
            if self._owns_livy:
                self._livy.set_logging_enabled(False)
        self._started = True
        return True

    ## @ingroup python_auctor
    def stop(self) -> None:
        """Shut down a Livy created by this object; safe to repeat."""
        if self._owns_livy:
            self._livy.shutdown()
        self._started = False

    ## @brief Return whether this Auctor object has been started.
    ## @ingroup python_auctor
    def is_started(self) -> bool:
        """Return whether this facade has been started."""
        return self._started

    def __enter__(self) -> "Auctor":
        """Attempt to start the facade and return it, even if start returns False."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Stop the facade without suppressing an exception from the context."""
        self.stop()
