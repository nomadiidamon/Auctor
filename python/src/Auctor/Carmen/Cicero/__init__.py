"""Cicero: all-or-nothing file reads that return content or `None`.

Every attempt is recorded in the shared Herodotus operation history.
"""

from .cicero import Cicero
from .environment import CiceroEnvironmentDefaults

__all__ = ["Cicero", "CiceroEnvironmentDefaults"]
