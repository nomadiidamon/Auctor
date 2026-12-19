from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from . import Scriptor, Stylus
from .Carmen.Cicero import Cicero
from .Carmen.Herodotus import Herodotus, OperationHistory
from .Carmen.Ovid import Ovid
from .Livy import Failure, Livy
from .Runtime import Runtime
from .Carmen._contract import validate_root


class Auctor:
    """One ready-wired Auctor runtime for a root directory."""

    def __init__(
        self,
        root=None,
        log_path=None,
        name: str = "Auctor",
        environment_overrides: Mapping[str, object] | None = None,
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
        self._livy.set_logging_enabled(enable_logging)

        history_environment = self._runtime.get_auctor_environment("Carmen.Herodotus")
        self._history = (
            history
            if history is not None
            else OperationHistory(environment=history_environment)
        )

        self._enable_logging = enable_logging
        self._started = False
        self._cicero = None
        self._ovid = None
        self._herodotus = None

    @property
    def runtime(self) -> Runtime:
        return self._runtime

    @property
    def livy(self) -> Livy:
        return self._livy

    @property
    def history(self) -> OperationHistory:
        return self._history

    @property
    def last_failure(self) -> Failure | None:
        """Return the Livy failure most recently recorded by this object."""
        return self._livy.get_last_failure()

    @property
    def log_file(self) -> Path | None:
        """Return the initialized Livy log path, or None when logging is disabled."""
        return self._livy.log_file

    @property
    def environment(self) -> Mapping[str, object]:
        return self._runtime.get_auctor_environment()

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

    @property
    def scriptor(self):
        return Scriptor

    @property
    def stylus(self):
        return Stylus

    def start(self) -> bool:
        """Initialize this object's Livy once; safe to repeat."""
        if self._started:
            return True
        if self._enable_logging:
            if not self._livy.initialize():
                return False
        else:
            self._livy.set_logging_enabled(False)
        self._started = True
        return True

    def stop(self) -> None:
        """Shut down a Livy created by this object; safe to repeat."""
        if self._owns_livy:
            self._livy.shutdown()
        self._started = False

    def is_started(self) -> bool:
        return self._started

    def __enter__(self) -> "Auctor":
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.stop()
