## @file python/src/Auctor/auctor.py
## @ingroup python_auctor
## @brief Ready-wired facade combining Auctor runtime components.

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from . import Scriptor, Stylus
from .Carmen.Cicero import Cicero
from .Carmen.Herodotus import Herodotus, OperationHistory
from .Carmen.Ovid import Ovid
from .environment import EnvironmentValue
from .Livy import Failure, Livy
from .Runtime import Runtime
from .Carmen._contract import validate_root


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
        self._history = (
            history
            if history is not None
            else OperationHistory(environment=history_environment)
        )

        self._enable_logging = enable_logging
        self._started = False
        self._cicero: Cicero | None = None
        self._ovid: Ovid | None = None
        self._herodotus: Herodotus | None = None

    ## @brief Return this object's Runtime coordinator.
    ## @ingroup python_auctor
    @property
    def runtime(self) -> Runtime:
        return self._runtime

    ## @brief Return this object's Livy logger.
    ## @ingroup python_auctor
    @property
    def livy(self) -> Livy:
        return self._livy

    ## @brief Return the shared operation history.
    ## @ingroup python_auctor
    @property
    def history(self) -> OperationHistory:
        return self._history

    ## @ingroup python_auctor
    @property
    def last_failure(self) -> Failure | None:
        """Return the Livy failure most recently recorded by this object."""
        return self._livy.get_last_failure()

    ## @ingroup python_auctor
    @property
    def log_file(self) -> Path | None:
        """Return the initialized Livy log path, or None when logging is disabled."""
        return self._livy.log_file

    ## @brief Return a snapshot of the effective environment settings.
    ## @ingroup python_auctor
    @property
    def environment(self) -> Mapping[str, object]:
        return self._runtime.get_auctor_environment()

    ## @brief Return the lazily initialized Cicero reader.
    ## @ingroup python_auctor
    @property
    def cicero(self) -> Cicero:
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
        return Scriptor

    ## @brief Return the Stylus utility namespace.
    ## @ingroup python_auctor
    @property
    def stylus(self):
        return Stylus

    ## @ingroup python_auctor
    def start(self) -> bool:
        """Initialize this object's Livy once; safe to repeat."""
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
        return self._started

    def __enter__(self) -> "Auctor":
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.stop()
