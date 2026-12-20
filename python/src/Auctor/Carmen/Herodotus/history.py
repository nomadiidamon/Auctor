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


class OperationOutcome(Enum):
    """Why a Carmen operation ended as it did."""

    SUCCEEDED = "succeeded"
    NO_MATCH = "no_match"
    NOT_FOUND = "not_found"
    ALREADY_EXISTS = "already_exists"
    DENIED = "denied"
    WRONG_TYPE = "wrong_type"
    TOO_LARGE = "too_large"
    NAME_TOO_LONG = "name_too_long"
    ENCODING_ERROR = "encoding_error"
    LOCKED = "locked"
    INVALID_CONTENT = "invalid_content"
    NOT_EMPTY = "not_empty"
    OTHER_ERROR = "other_error"


@dataclass(frozen=True)
class OperationRecord:
    """One attempted operation. Content is never stored."""

    sequence: int
    operation: str
    component: str
    path: str
    target: Optional[str]
    succeeded: bool
    outcome: OperationOutcome
    count: Optional[int]
    error: Optional[str]
    timestamp: str

    def to_dict(self) -> dict[str, Any]:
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


@dataclass
class EditReport:
    """Caller-owned detail that an edit operation fills in before returning."""

    outcome: Optional[OperationOutcome] = None
    count: Optional[int] = None


class OperationHistory:
    """A bounded, thread-safe timeline of operation records."""

    def __init__(
        self,
        max_records: Optional[int] = None,
        environment: Optional[Mapping[str, object]] = None,
    ) -> None:
        if max_records is None:
            settings = dict(environment) if environment is not None else get_auctor_environment("Carmen.Herodotus")
            max_records = settings.get("MAX_HISTORY", 1000)
        if isinstance(max_records, bool) or not isinstance(max_records, int):
            raise TypeError("max_records must be an int")
        if max_records < 0:
            raise ValueError("max_records must not be negative")
        self._max_records = max_records
        self._records: deque[OperationRecord] = deque(maxlen=max_records)
        self._sequence = 0
        self._lock = threading.RLock()

    @property
    def max_records(self) -> int:
        return self._max_records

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

    def entries(self) -> tuple[OperationRecord, ...]:
        """Snapshot, oldest first."""
        with self._lock:
            return tuple(self._records)

    def last(self) -> Optional[OperationRecord]:
        with self._lock:
            return self._records[-1] if self._records else None

    def failures(self) -> tuple[OperationRecord, ...]:
        return self.filter(succeeded=False)

    def filter(
        self,
        operation: Optional[str] = None,
        path: Optional[PathLike] = None,
        succeeded: Optional[bool] = None,
    ) -> tuple[OperationRecord, ...]:
        wanted_path = None if path is None else str(Path(path))
        return tuple(
            entry
            for entry in self.entries()
            if (operation is None or entry.operation == operation)
            and (wanted_path is None or entry.path == wanted_path)
            and (succeeded is None or entry.succeeded == succeeded)
        )

    def clear(self) -> None:
        """Drop all records; sequence numbers keep increasing."""
        with self._lock:
            self._records.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)
