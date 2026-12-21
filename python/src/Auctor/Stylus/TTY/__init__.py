## @file python/src/Auctor/Stylus/TTY/__init__.py
## @ingroup python_stylus_tty
## @brief Terminal state utilities.

"""Terminal state utilities."""

from .environment import TTYEnvironmentDefaults
from .tty import TTY

__all__ = ["TTY", "TTYEnvironmentDefaults"]
