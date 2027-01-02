## @file python/src/Auctor/Carmen/Herodotus/history.py
## @ingroup python_herodotus
## @brief Bounded operation records and outcomes for Carmen.

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Optional

from Auctor.Carmen._contract import PathLike
from Auctor.Runtime import get_auctor_environment


## @class OperationOutcome
## @ingroup python_herodotus
class OperationOutcome(Enum):
    """Why a Carmen operation ended as it did."""

    ## @brief Operation completed successfully.
    ## @var SUCCEEDED
    ## @ingroup python_herodotus
    SUCCEEDED = "succeeded"
    ## @brief Operation found no matching entries.
    ## @var NO_MATCH
    ## @ingroup python_herodotus
    NO_MATCH = "no_match"
    ## @brief Requested path or item was not found.
    ## @var NOT_FOUND
    ## @ingroup python_herodotus
    NOT_FOUND = "not_found"
    ## @brief Target already exists.
    ## @var ALREADY_EXISTS
    ## @ingroup python_herodotus
    ALREADY_EXISTS = "already_exists"
    ## @brief Operation was denied by the filesystem.
    ## @var DENIED
    ## @ingroup python_herodotus
    DENIED = "denied"
    ## @brief Path has an unexpected filesystem type.
    ## @var WRONG_TYPE
    ## @ingroup python_herodotus
    WRONG_TYPE = "wrong_type"
    ## @brief Input exceeded the configured size limit.
    ## @var TOO_LARGE
    ## @ingroup python_herodotus
    TOO_LARGE = "too_large"
    ## @brief Path component exceeded a filesystem name limit.
    ## @var NAME_TOO_LONG
    ## @ingroup python_herodotus
    NAME_TOO_LONG = "name_too_long"
    ## @brief Path resolution followed too many symbolic links.
    ## @var SYMLINK_LOOP
    ## @ingroup python_herodotus
    SYMLINK_LOOP = "symlink_loop"
    ## @brief Text could not be decoded or encoded.
    ## @var ENCODING_ERROR
    ## @ingroup python_herodotus
    ENCODING_ERROR = "encoding_error"
    ## @brief Required file lock was unavailable.
    ## @var LOCKED
    ## @ingroup python_herodotus
    LOCKED = "locked"
    ## @brief Content failed parsing or validation.
    ## @var INVALID_CONTENT
    ## @ingroup python_herodotus
    INVALID_CONTENT = "invalid_content"
    ## @brief Directory was not empty.
    ## @var NOT_EMPTY
    ## @ingroup python_herodotus
    NOT_EMPTY = "not_empty"
    ## @brief Operation failed for another expected reason.
    ## @var OTHER_ERROR
    ## @ingroup python_herodotus
    OTHER_ERROR = "other_error"


## @class OperationRecord
## @ingroup python_herodotus
@dataclass(frozen=True)
class OperationRecord:
    """One attempted operation; diagnostic errors can include source excerpts."""

    ## @brief Monotonically increasing operation sequence number.
    ## @var sequence
    ## @ingroup python_herodotus
    sequence: int
    ## @brief Name of the attempted operation.
    ## @var operation
    ## @ingroup python_herodotus
    operation: str
    ## @brief Auctor component that performed the operation.
    ## @var component
    ## @ingroup python_herodotus
    component: str
    ## @brief Path associated with the operation.
    ## @var path
    ## @ingroup python_herodotus
    path: str
    ## @brief Optional destination path for the operation.
    ## @var target
    ## @ingroup python_herodotus
    target: Optional[str]
    ## @brief Whether the operation succeeded.
    ## @var succeeded
    ## @ingroup python_herodotus
    succeeded: bool
    ## @brief Classified outcome of the operation.
    ## @ingroup python_herodotus
    outcome: OperationOutcome
    ## @brief Optional number of affected items.
    ## @var count
    ## @ingroup python_herodotus
    count: Optional[int]
    ## @brief Optional diagnostic message for a failure.
    ## @var error
    ## @ingroup python_herodotus
    error: Optional[str]
    ## @brief Operation time in ISO 8601 format.
    ## @var timestamp
    ## @ingroup python_herodotus
    timestamp: str

    ## @brief Return this operation record as a plain dictionary.
    ## @ingroup python_herodotus
    def to_dict(self) -> dict[str, Any]:
        """Return the record as a dictionary with the outcome's string value."""
        return {
            "sequence": self.sequence,
            "operation": self.operation,
            "component": self.component,
            "path": self.path,
            "target": self.target,
            "succeeded": self.succeeded,
            "outcome": self.outcome.value,
            "count": self.count,
            "error": self.error,
            "timestamp": self.timestamp,
        }


## @class EditReport
## @ingroup python_herodotus
@dataclass
class EditReport:
    """Caller-owned detail that an edit operation fills in before returning."""

    ## @brief Outcome reported by the edit operation.
    ## @var outcome
    ## @ingroup python_herodotus
    outcome: Optional[OperationOutcome] = None
    ## @brief Number of items affected by the edit, if known.
    ## @var count
    ## @ingroup python_herodotus
    count: Optional[int] = None


## @class OperationHistory
## @ingroup python_herodotus
class OperationHistory:
    """A bounded, thread-safe timeline of operation records."""

    ## @ingroup python_herodotus
    def __init__(
        self,
        max_records: Optional[int] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        """Create a history using the supplied limit or the environment default.

        A limit that is not an integer raises `TypeError`; a negative limit
        raises `ValueError`.
        """
        if max_records is None:
            settings: Mapping[str, Any] = (
                dict(environment) if environment is not None else get_auctor_environment("Carmen.Herodotus")
            )
            max_records = settings.get("MAX_HISTORY", 1000)
        if isinstance(max_records, bool) or not isinstance(max_records, int):
            raise TypeError("max_records must be an int")
        if max_records < 0:
            raise ValueError("max_records must not be negative")
        self._max_records = max_records
        self._records: deque[OperationRecord] = deque(maxlen=max_records)
        self._sequence = 0
        self._lock = threading.RLock()

    ## @brief Return the maximum number of history records retained.
    ## @ingroup python_herodotus
    @property
    def max_records(self) -> int:
        """Return the maximum number of retained records."""
        return self._max_records

    ## @ingroup python_herodotus
    def record(
        self,
        operation: str,
        component: str,
        path: PathLike,
        outcome: OperationOutcome,
        *,
        target: Optional[PathLike] = None,
        count: Optional[int] = None,
        error: Optional[str] = None,
    ) -> OperationRecord:
        """Append a record and return it; with `max_records=0` it is returned but not kept."""
        with self._lock:
            self._sequence += 1
            entry = OperationRecord(
                sequence=self._sequence,
                operation=operation,
                component=component,
                path=str(path),
                target=None if target is None else str(target),
                succeeded=outcome is OperationOutcome.SUCCEEDED,
                outcome=outcome,
                count=count,
                error=error,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            self._records.append(entry)
            return entry

    ## @ingroup python_herodotus
    def entries(self) -> tuple[OperationRecord, ...]:
        """Return a snapshot of retained records from oldest to newest.

        The returned tuple is independent of later history updates.
        """
        with self._lock:
            return tuple(self._records)

    ## @brief Return the newest operation record, if one exists.
    ## @ingroup python_herodotus
    def last(self) -> Optional[OperationRecord]:
        """Return the newest retained record, or None if the history is empty."""
        with self._lock:
            return self._records[-1] if self._records else None

    ## @brief Return a snapshot containing failed operation records.
    ## @ingroup python_herodotus
    def failures(self) -> tuple[OperationRecord, ...]:
        """Return failed records in oldest-first order."""
        return self.filter(succeeded=False)

    ## @brief Return records matching the supplied operation criteria.
    ## @ingroup python_herodotus
    def filter(
        self,
        operation: Optional[str] = None,
        path: Optional[PathLike] = None,
        succeeded: Optional[bool] = None,
    ) -> tuple[OperationRecord, ...]:
        """Return an oldest-first snapshot matching all supplied criteria.

        The requested path is converted through Path and compared exactly to
        the stored path string. None leaves the corresponding criterion unset.
        A path of an unsupported type raises `TypeError`.
        """
        wanted_path = None if path is None else str(Path(path))
        return tuple(
            entry
            for entry in self.entries()
            if (operation is None or entry.operation == operation)
            and (wanted_path is None or entry.path == wanted_path)
            and (succeeded is None or entry.succeeded == succeeded)
        )

    ## @ingroup python_herodotus
    def clear(self) -> None:
        """Drop all records; sequence numbers keep increasing."""
        with self._lock:
            self._records.clear()

    def __len__(self) -> int:
        """Return the number of retained records."""
        with self._lock:
            return len(self._records)
