## @file python/src/Auctor/Stylus/__init__.py
## @ingroup python_stylus
## @brief Stylus: terminal utilities (colors, TTY, prompts, spinner).

"""Stylus: terminal utilities (colors, TTY, prompts, spinner)."""

from . import TTY, Colors, Prompt, Spinner
from .Colors import Style

# `Colors`, `Prompt`, `Spinner` and `TTY` stay subpackages.
__all__ = ["Colors", "Prompt", "Spinner", "Style", "TTY"]
