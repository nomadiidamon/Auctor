"""Ovid: atomic writes and read-modify-write edits that return `True` or `False`.

Every attempt is recorded in the shared Herodotus operation history.
"""

from .environment import OvidEnvironmentDefaults
from .ovid import Ovid

__all__ = ["Ovid", "OvidEnvironmentDefaults"]
