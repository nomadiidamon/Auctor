"""Shared commands for the GitHub workflows and the pre-commit hooks.

Usage: python tools/tasks.py <command> [options]

  versions [--tag TAG] [--github-output]   verify checked-in versions, optionally against a release tag
  encoding                                 verify that repository text files are UTF-8
  latex-anchors [directory]                remove duplicate anchors from Doxygen's LaTeX output
  lint [--fix] [--if-staged]               lint and format-check through tools/lint.py
  install [--editable] [--without-yaml]    install the package with its development dependencies
  test [--ci] [--if-staged] [pytest args]  run pytest from python/
  merge-conflicts                          reject staged merge conflict markers

Only the standard library is used, so CI can run this before anything is installed.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from configparser import ConfigParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = ROOT / "python"
TOOLS_DIR = ROOT / "tools"

# Staged paths that can change what a check reports.
TEST_INPUTS = re.compile(
    r"^(python/|tools/|examples/|docs/|scripts/|cpp/src/|\.github/workflows/"
    r"|(project\.ini|Doxyfile|ruff\.toml|README\.md)$)"
)
LINT_INPUTS = re.compile(r"(\.pyi?|(^|/)(ruff|pyproject)\.toml)$")
CONFLICT_MARKER = re.compile(r"^\+(<<<<<<< |=======$|>>>>>>> )")


def _run(*command: str, cwd: Path = ROOT) -> int:
    sys.stdout.flush()
    return subprocess.call(command, cwd=cwd)


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, check=True, encoding="utf-8", errors="replace"
    ).stdout


def _skip(variable: str, inputs: re.Pattern[str], what: str) -> bool:
    """Decide whether a hook check is unnecessary for the staged files."""
    if os.environ.get(variable) == "1":
        print(f"{variable}=1 set, skipping {what}.")
        return True
    staged = _git("diff", "--cached", "--name-only", "--diff-filter=ACMRD", "-z").split("\0")
    if not any(inputs.search(name) for name in staged):
        print(f"No staged files affect {what}; skipping.")
        return True
    return False


def versions(args: argparse.Namespace) -> int:
    result = _run(sys.executable, str(TOOLS_DIR / "check_versions.py"))
    if result:
        return result
    config = ConfigParser(interpolation=None)
    config.read(ROOT / "project.ini", encoding="utf-8")
    name, version = config["project"]["name"], config["project"]["version"]
    if args.tag is not None and args.tag.removeprefix("v") != version:
        print(f"::error title=Version mismatch::Package {version} does not match tag {args.tag}.")
        return 1
    if args.github_output:
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write(f"name={safe_name}\nversion={version}\npdf_name={safe_name}-v{version}.pdf\n")
    return 0


def encoding(args: argparse.Namespace) -> int:
    return _run(sys.executable, str(TOOLS_DIR / "fix_encoding.py"), "--check")


def latex_anchors(args: argparse.Namespace) -> int:
    from GenerateDocumentation import fix_latex_anchors

    fix_latex_anchors(ROOT / args.directory)
    return 0


def lint(args: argparse.Namespace) -> int:
    if args.if_staged and _skip("SKIP_LINT", LINT_INPUTS, "lint"):
        return 0
    mode = "--fix" if args.fix else "--check"
    result = _run(sys.executable, str(TOOLS_DIR / "lint.py"), mode)
    if result and args.if_staged:
        print("Fix the findings, stage the changes, or set SKIP_LINT=1 to bypass this hook.")
    return result


def install(args: argparse.Namespace) -> int:
    editable = ["-e"] if args.editable else []
    # Without the yaml extra, only what the tests need besides PyYAML is added.
    target = [".", "pytest", "chardet"] if args.without_yaml else [".[dev]"]
    return _run(sys.executable, "-m", "pip", "install", *editable, *target, cwd=PYTHON_DIR)


def test(args: argparse.Namespace) -> int:
    if args.if_staged and _skip("SKIP_TESTS", TEST_INPUTS, "tests"):
        return 0
    ci = ["--tb=short", "-p", "no:cacheprovider", "--junitxml=test-results.xml"] if args.ci else []
    result = _run(sys.executable, "-m", "pytest", "-ra", *ci, *args.pytest_args, cwd=PYTHON_DIR)
    if result and args.if_staged:
        print("Fix the failures or set SKIP_TESTS=1 to bypass this hook.")
    return result


def merge_conflicts(args: argparse.Namespace) -> int:
    diff = _git("diff", "--cached", "--no-ext-diff", "--unified=0")
    if any(CONFLICT_MARKER.match(line) for line in diff.splitlines()):
        print("ERROR: Merge conflict markers found in staged changes.")
        return 1
    print("No merge conflict markers found.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, handler):
        command = commands.add_parser(name, allow_abbrev=False)
        command.set_defaults(handler=handler)
        return command

    command = add("versions", versions)
    command.add_argument("--tag")
    command.add_argument("--github-output", action="store_true")
    add("encoding", encoding)
    command = add("latex-anchors", latex_anchors)
    command.add_argument("directory", nargs="?", default="docs/latex")
    command = add("lint", lint)
    command.add_argument("--fix", action="store_true")
    command.add_argument("--if-staged", action="store_true")
    command = add("install", install)
    command.add_argument("--editable", action="store_true")
    command.add_argument("--without-yaml", action="store_true")
    command = add("test", test)
    command.add_argument("--ci", action="store_true")
    command.add_argument("--if-staged", action="store_true")
    add("merge-conflicts", merge_conflicts)

    args, extra = parser.parse_known_args(argv)
    if args.command == "test":
        args.pytest_args = extra
    elif extra:
        parser.error(f"unrecognized arguments: {' '.join(extra)}")
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
