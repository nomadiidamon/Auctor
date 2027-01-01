"""Lint and format-check the repository's Python files with Ruff.

Usage: python tools/lint.py [--check | --fix] [paths ...]

--check (default) changes nothing and lists the files that need adjustment.
--fix rewrites files in place, then reports whatever has to be fixed by hand.
Settings are in ruff.toml. Exits 0 when clean, 1 when files need work and 2 when Ruff cannot run.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATHS = ("python", "tools", "examples")


def _ruff(*args: str) -> int:
    # Flush so our headings stay in order with Ruff's output in CI logs.
    sys.stdout.flush()
    return subprocess.call([sys.executable, "-m", "ruff", *args], cwd=ROOT)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report files that need adjustment (default)")
    mode.add_argument("--fix", action="store_true", help="fix improperly formatted files in place")
    parser.add_argument("paths", nargs="*", help=f"files or folders to check (default: {' '.join(DEFAULT_PATHS)})")
    args = parser.parse_args(argv)

    if importlib.util.find_spec("ruff") is None:
        print('ERROR: Ruff is not installed. Run: python -m pip install -e "python/.[dev]"', file=sys.stderr)
        return 2

    # Paths given on the command line are relative to the caller, not the repository.
    paths = [os.path.abspath(path) for path in args.paths] or list(DEFAULT_PATHS)
    if args.fix:
        print("== Fixing lint findings")
        lint = _ruff("check", "--fix", *paths)
        print("== Formatting")
        formatting = _ruff("format", *paths)
    else:
        print("== Lint findings")
        lint = _ruff("check", "--output-format", "concise", *paths)
        print("== Files that need formatting")
        formatting = _ruff("format", "--check", *paths)

    if lint > 1 or formatting > 1:
        return 2
    if lint or formatting:
        hint = "Fix the remaining findings by hand." if args.fix else "Run: python tools/lint.py --fix"
        print(f"\nFiles need adjustment. {hint}", file=sys.stderr)
        return 1
    print("\nLint and format checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
