## @file python/src/Auctor/Livy/category.py
## @ingroup python_livy_category
## @brief Named logging categories for Livy.

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from .failure import Failure
    from .livy import Livy


## @class Category
## @ingroup python_livy_category
class Category:
    """A named logging view onto a Livy instance."""

    ## @ingroup python_livy_category
    def __init__(self, livy: "Livy", name: str) -> None:
        self._livy = livy
        self.name = name

    ## @brief Log an informational message in this category.
    ## @ingroup python_livy_category
    def info(self, message: str, **context: Any) -> None:
        """Log an informational message with this category and optional context."""
        self._livy._log(logging.INFO, message, self.name, context)

    ## @brief Log a debug message in this category.
    ## @ingroup python_livy_category
    def debug(self, message: str, **context: Any) -> None:
        """Log a debug message with this category and optional context."""
        self._livy._log(logging.DEBUG, message, self.name, context)

    ## @brief Log a warning message in this category.
    ## @ingroup python_livy_category
    def warning(self, message: str, **context: Any) -> None:
        """Log a warning with this category and optional context."""
        self._livy._log(logging.WARNING, message, self.name, context)

    ## @ingroup python_livy_category
    def error(self, message: str, **context: Any) -> None:
        """Log an error and update this category's last failure."""
        self._livy._log(logging.ERROR, message, self.name, context)

    ## @brief Log an exception and update this category's failure state.
    ## @ingroup python_livy_category
    def exception(self, exc: BaseException, message: str = "", **context: Any) -> None:
        """Log an exception traceback and record it as this category's last failure."""
        self._livy._log_exception(exc, message, self.name, context)

    ## @ingroup python_livy_category
    def get_last_failure(self) -> Optional[Failure]:
        """Return this category's most recent failure, or `None`."""
        return self._livy.get_last_failure(self.name)
