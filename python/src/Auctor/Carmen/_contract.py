## @file python/src/Auctor/Carmen/_contract.py
## @ingroup python_carmen_contract
## @brief Path handling shared by Cicero, Ovid, and Herodotus.

"""Path handling shared by Cicero, Ovid, and Herodotus."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Union

## @brief Path input accepted by Carmen filesystem operations.
## @var PathLike
## @ingroup python_carmen_contract
PathLike = Union[str, "os.PathLike[str]"]

# Expected operational failures; anything else is a programming error and propagates.
## @brief Exceptions treated as expected filesystem failures.
## @var FAILURE_EXCEPTIONS
## @ingroup python_carmen_contract
FAILURE_EXCEPTIONS = (OSError, UnicodeError)


def _check(value: object, name: str) -> None:
    if not isinstance(value, (str, os.PathLike)):
        raise TypeError(f"{name} must be a str or os.PathLike, not {type(value).__name__}")
    if isinstance(value, str) and not value:
        raise ValueError(f"{name} must not be empty")


## @ingroup python_carmen_contract
def validate_root(root: PathLike | None) -> Path | None:
    """Return `root` as a `Path`, or `None`; wrong types raise `TypeError`."""
    if root is None:
        return None
    _check(root, "root")
    return Path(root)


## @ingroup python_carmen_contract
def resolve_path(root: Path | None, path: PathLike) -> Path:
    """Return `root / path`; root is context, not a sandbox (absolute paths and `..` win)."""
    _check(path, "path")
    return root / path if root is not None else Path(path)


## @ingroup python_carmen_contract
def path_component_is_too_long(path: PathLike) -> bool:
    """Return whether a path component exceeds common filesystem name limits."""
    raw = os.fspath(path)
    parts = Path(raw).parts
    for part in parts:
        if os.name == "nt":
            if len(part) > 255:
                return True
        elif len(os.fsencode(part)) > 255:
            return True
    return False
