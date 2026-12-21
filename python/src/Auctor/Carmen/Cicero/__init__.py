## @file python/src/Auctor/Carmen/Cicero/__init__.py
## @ingroup python_cicero
## @brief Cicero: all-or-nothing file reads that return content or `None`.

"""Cicero: all-or-nothing file reads that return content or `None`.

Every attempt is recorded in the shared Herodotus operation history.
"""

from .cicero import Cicero
from .environment import CiceroEnvironmentDefaults

__all__ = ["Cicero", "CiceroEnvironmentDefaults"]
