## @file python/src/Auctor/Livy/failure.py
## @ingroup python_livy_failure
## @brief Diagnostic failure details recorded by Livy.

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


## @class Failure
## @ingroup python_livy_failure
@dataclass(frozen=True)
class Failure:
    """Diagnostic detail for the most recent failure of a Livy instance."""

    ## @brief Logging severity of the failure.
    ## @var level
    ## @ingroup python_livy_failure
    level: str
    ## @brief Human-readable failure message.
    ## @var message
    ## @ingroup python_livy_failure
    message: str
    ## @brief Optional logging category associated with the failure.
    ## @var category
    ## @ingroup python_livy_failure
    category: Optional[str]
    ## @brief Failure time in ISO 8601 format.
    ## @var timestamp
    ## @ingroup python_livy_failure
    timestamp: str
    ## @brief Optional formatted exception detail.
    ## @var exception
    ## @ingroup python_livy_failure
    exception: Optional[str] = None

    ## @brief Return this failure detail as a plain dictionary.
    ## @ingroup python_livy_failure
    def to_dict(self) -> dict[str, Any]:
        """Return the failure fields as a dictionary, including optional `None` values."""
        return {
            "level": self.level,
            "message": self.message,
            "category": self.category,
            "timestamp": self.timestamp,
            "exception": self.exception,
        }
