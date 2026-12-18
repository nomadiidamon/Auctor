import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def version_tree(tmp_path):
    checker = tmp_path / "tools" / "check_versions.py"
    checker.parent.mkdir()
    checker.write_bytes((ROOT / "tools" / "check_versions.py").read_bytes())
    package = tmp_path / "python" / "src" / "Auctor" / "__init__.py"
    package.parent.mkdir(parents=True)
    (tmp_path / "project.ini").write_text("[project]\nversion = 1.2.3\n", encoding="utf-8")
    package.write_text('__version__ = "1.2.3"\n', encoding="utf-8")
    (tmp_path / "Doxyfile").write_text("PROJECT_NUMBER = 1.2.3\n", encoding="utf-8")
    return tmp_path


def run_check(root):
    return subprocess.run(
        [sys.executable, str(root / "tools" / "check_versions.py")],
        capture_output=True,
        text=True,
        check=False,
    )


def test_versions_match(version_tree):
    result = run_check(version_tree)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("package", "doxygen", "expected_errors"),
    [
        ("2.0", "1.2.3", ("Auctor package",)),
        ("1.2.3", "2.0", ("Doxyfile",)),
        ("2.0", "2.0", ("Auctor package", "Doxyfile")),
    ],
)
def test_reports_each_version_that_deviates(version_tree, package, doxygen, expected_errors):
    (version_tree / "python" / "src" / "Auctor" / "__init__.py").write_text(
        f'__version__ = "{package}"\n', encoding="utf-8"
    )
    (version_tree / "Doxyfile").write_text(f'PROJECT_NUMBER = "{doxygen}"\n', encoding="utf-8")

    result = run_check(version_tree)

    assert result.returncode == 1
    for label in ("Auctor package", "Doxyfile"):
        assert (f"ERROR: {label} version" in result.stderr) == (label in expected_errors)
    assert "project.ini version 1.2.3" in result.stderr


def test_missing_versions_fail_with_their_names(version_tree):
    (version_tree / "python" / "src" / "Auctor" / "__init__.py").write_text("", encoding="utf-8")
    (version_tree / "Doxyfile").write_text("", encoding="utf-8")

    result = run_check(version_tree)

    assert result.returncode == 1
    assert "Cannot read Auctor package version" in result.stderr
    assert "Cannot read Doxyfile version" in result.stderr


def test_missing_project_version_fails(version_tree):
    (version_tree / "project.ini").write_text("[project]\n", encoding="utf-8")

    result = run_check(version_tree)

    assert result.returncode == 1
    assert "Cannot read project.ini version" in result.stderr
