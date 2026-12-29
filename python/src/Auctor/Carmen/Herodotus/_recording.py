## @file python/src/Auctor/Carmen/Herodotus/_recording.py
## @ingroup python_herodotus
## @brief Internal attempt/record/log helper shared by Herodotus, Cicero, and Ovid.

"""Internal attempt/record/log helper shared by Herodotus, Cicero, and Ovid."""

from __future__ import annotations

import errno
from typing import Any, Callable, NamedTuple, Optional, TypeVar

from Auctor.Carmen._contract import FAILURE_EXCEPTIONS, PathLike, path_component_is_too_long
from Auctor.Livy import Category, Livy

from .history import EditReport, OperationHistory, OperationOutcome

## @brief Generic result type for recorded operations.
## @ingroup python_herodotus
T = TypeVar("T")

_WARNING_OUTCOMES = frozenset({
    OperationOutcome.NOT_FOUND,
    OperationOutcome.NO_MATCH,
    OperationOutcome.LOCKED,
})


## @class OperationFailed
## @ingroup python_herodotus
class OperationFailed(Exception):
    """Raised inside an action to report an expected failure that is not an OSError."""

    ## @ingroup python_herodotus
    def __init__(self, outcome: OperationOutcome, message: str) -> None:
        super().__init__(message)
        self.outcome = outcome


## @class Done
## @ingroup python_herodotus
class Done(NamedTuple):
    """A successful action result that also carries an affected-item count."""

    ## @brief Value returned by the completed action.
    ## @var value
    ## @ingroup python_herodotus
    value: Any
    ## @brief Number of affected items, when available.
    ## @var count
    ## @ingroup python_herodotus
    count: Optional[int] = None  # type: ignore[assignment]  # shadows tuple.count; kept for API compatibility


## @brief Map an expected operation exception to its outcome and message.
## @ingroup python_herodotus
def classify(exc: BaseException) -> OperationOutcome:
    if isinstance(exc, OSError):
        if exc.errno == errno.ENAMETOOLONG:
            return OperationOutcome.NAME_TOO_LONG
        if exc.errno == errno.ENOTEMPTY:
            return OperationOutcome.NOT_EMPTY
        if exc.errno == errno.ELOOP:
            return OperationOutcome.SYMLINK_LOOP
        winerror = getattr(exc, "winerror", None)
        if winerror == 206:  # ERROR_FILENAME_EXCED_RANGE
            return OperationOutcome.NAME_TOO_LONG
        if winerror == 145:  # ERROR_DIR_NOT_EMPTY
            return OperationOutcome.NOT_EMPTY
        if winerror == 1921:  # ERROR_CANT_RESOLVE_FILENAME
            return OperationOutcome.SYMLINK_LOOP
    if isinstance(exc, FileNotFoundError):
        return OperationOutcome.NOT_FOUND
    if isinstance(exc, FileExistsError):
        return OperationOutcome.ALREADY_EXISTS
    if isinstance(exc, PermissionError):
        return OperationOutcome.DENIED
    if isinstance(exc, (IsADirectoryError, NotADirectoryError)):
        return OperationOutcome.WRONG_TYPE
    if isinstance(exc, UnicodeError):
        return OperationOutcome.ENCODING_ERROR
    return OperationOutcome.OTHER_ERROR


## @class Recorder
## @ingroup python_herodotus
class Recorder:
    """Runs operations for one Carmen component, recording each attempt and reporting failures."""

    ## @ingroup python_herodotus
    def __init__(
        self,
        component: str,
        history: Optional[OperationHistory] = None,
        livy: Optional[Livy | Category] = None,
    ) -> None:
        if history is None:
            history = OperationHistory()
        elif not isinstance(history, OperationHistory):
            raise TypeError("history must be an OperationHistory")

        category: Optional[Category]
        if livy is None:
            category = None
        elif isinstance(livy, Livy):
            category = livy.create_category(f"Carmen.{component}")
        elif isinstance(livy, Category):
            category = livy
        else:
            raise TypeError("livy must be a Livy or Category")

        self.component = component
        self.history = history
        self._category = category

    ## @ingroup python_herodotus
    def run(
        self,
        operation: str,
        path: PathLike,
        action: Callable[[], Any],
        failure: T,
        *,
        target: Optional[PathLike] = None,
        log: bool = True,
        report: Optional[EditReport] = None,
    ) -> Any:
        """Return the action's value, or `failure` after an expected failure.

        A supplied `report` receives the outcome and count before this returns.
        """
        if path_component_is_too_long(path):
            outcome = OperationOutcome.NAME_TOO_LONG
            error = "filesystem name or path component is too long"
            self.history.record(operation, self.component, path, outcome, target=target, error=error)
            if log and self._category is not None:
                self._category.error(f"{operation} failed ({outcome.value}): {error}")
            if report is not None:
                report.outcome = outcome
                report.count = None
            return failure
        try:
            result = action()
        except OperationFailed as exc:
            outcome, error = exc.outcome, str(exc)
        except FAILURE_EXCEPTIONS as exc:
            outcome, error = classify(exc), f"{type(exc).__name__}: {exc}"
        else:
            count = None
            if isinstance(result, Done):
                result, count = result
            self.history.record(
                operation, self.component, path, OperationOutcome.SUCCEEDED, target=target, count=count
            )
            if report is not None:
                report.outcome, report.count = OperationOutcome.SUCCEEDED, count
            return result

        self.history.record(
            operation, self.component, path, outcome, target=target, error=error
        )
        if report is not None:
            report.outcome, report.count = outcome, None
        if log and self._category is not None:
            log_method = (
                self._category.warning if outcome in _WARNING_OUTCOMES else self._category.error
            )
            log_method(f"{operation} failed ({outcome.value}): {error}", path=str(path))
        return failure
