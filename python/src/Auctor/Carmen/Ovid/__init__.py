## @file python/src/Auctor/Carmen/Ovid/__init__.py
## @ingroup python_ovid
## @brief Ovid: atomic writes and read-modify-write edits that return `True` or `False`.

"""Ovid: atomic writes and read-modify-write edits that return `True` or `False`.

Every attempt is recorded in the shared Herodotus operation history.
"""

from .environment import OvidEnvironmentDefaults
from .ovid import Ovid

__all__ = ["Ovid", "OvidEnvironmentDefaults"]
