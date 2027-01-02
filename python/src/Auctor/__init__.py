## @file python/src/Auctor/__init__.py
## @ingroup python_api
## @brief Auctor: A standalone utility library for diagnostics, filesystem operations, data processing,
## and terminal interaction.

"""Auctor: A standalone utility library for diagnostics, filesystem operations, data processing,
and terminal interaction.
"""

# Import order matters: submodules import EnvironmentDefaults and the Runtime functions from this package.
# isort: off
from .environment import EnvironmentDefaults
from .Runtime import initialize_auctor, is_auctor_initialized, shutdown_auctor
from .Carmen.Herodotus import (
    EditReport,
    OperationHistory,
    OperationOutcome,
    OperationRecord,
)
from .Livy import Category, Failure, shutdown_all
from .auctor import Auctor

# isort: on

__version__ = "0.4.5"

__all__ = [
    "__version__",
    "Auctor",
    "EnvironmentDefaults",
    "Category",
    "Failure",
    "shutdown_all",
    "OperationHistory",
    "OperationRecord",
    "OperationOutcome",
    "EditReport",
    "initialize_auctor",
    "shutdown_auctor",
    "is_auctor_initialized",
]
