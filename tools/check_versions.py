"""Check checked-in versions against the project metadata."""

import ast
import re
import sys
from configparser import ConfigParser
from configparser import Error as ConfigError
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_package_version(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    values = [
        node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    ]
    if len(values) != 1 or not values[0].strip():
        raise ValueError("expected exactly one nonempty literal __version__")
    return values[0]


def read_doxygen_version(path):
    matches = re.findall(
        r"^\s*PROJECT_NUMBER\s*=\s*(.*?)\s*$",
        path.read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    )
    if len(matches) != 1:
        raise ValueError("expected exactly one PROJECT_NUMBER")
    version = matches[0].strip().strip('"').strip()
    if not version:
        raise ValueError("PROJECT_NUMBER is empty")
    return version


def main():
    config = ConfigParser(interpolation=None)
    try:
        with (ROOT / "project.ini").open(encoding="utf-8") as project_file:
            config.read_file(project_file)
        expected = config["project"]["version"].strip()
        if not expected:
            raise ValueError("project version is empty")
    except (OSError, UnicodeError, ConfigError, KeyError, ValueError) as error:
        print(f"ERROR: Cannot read project.ini version: {error}", file=sys.stderr)
        return 1

    print(f"project.ini version: {expected}")
    failed = False
    for label, path, reader in (
        ("Auctor package", ROOT / "python" / "src" / "Auctor" / "__init__.py", read_package_version),
        ("Doxyfile", ROOT / "Doxyfile", read_doxygen_version),
    ):
        try:
            version = reader(path)
        except (OSError, UnicodeError, SyntaxError, ValueError) as error:
            print(f"ERROR: Cannot read {label} version: {error}", file=sys.stderr)
            failed = True
            continue
        if version != expected:
            print(f"ERROR: {label} version {version} deviates from project.ini version {expected}", file=sys.stderr)
            failed = True
        else:
            print(f"{label} version: {version} (matches)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
