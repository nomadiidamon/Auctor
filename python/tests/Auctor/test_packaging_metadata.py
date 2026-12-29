import runpy
import sys
import types
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("source_distribution", [False, True])
def test_setup_uses_project_metadata(tmp_path, monkeypatch, source_distribution):
    python_dir = tmp_path / "python"
    python_dir.mkdir()
    setup_file = python_dir / "setup.py"
    setup_file.write_bytes((ROOT / "python" / "setup.py").read_bytes())
    (python_dir / "README.md").write_text("Package readme", encoding="utf-8")
    project_dir = python_dir if source_distribution else tmp_path
    (project_dir / "project.ini").write_text(
        "[project]\n"
        "python_package = example-distribution\n"
        "version = 1.2.3\n"
        'description = "Example description"\n'
        "homepage = https://example.com/project\n"
        "license = MIT\n"
        "[contributors]\n"
        "maintainers = Example Maintainer\n"
        "[compatibility]\n"
        "python_requires = >=3.11\n",
        encoding="utf-8",
    )

    captured = {}
    setuptools = types.ModuleType("setuptools")
    setuptools.setup = lambda **kwargs: captured.update(kwargs)
    setuptools.find_packages = lambda **kwargs: ["Auctor"]
    command = types.ModuleType("setuptools.command")
    sdist_module = types.ModuleType("setuptools.command.sdist")
    sdist_module.sdist = type("sdist", (), {})
    monkeypatch.setitem(sys.modules, "setuptools", setuptools)
    monkeypatch.setitem(sys.modules, "setuptools.command", command)
    monkeypatch.setitem(sys.modules, "setuptools.command.sdist", sdist_module)

    runpy.run_path(str(setup_file))

    assert captured["name"] == "example-distribution"
    assert captured["version"] == "1.2.3"
    assert captured["description"] == "Example description"
    assert captured["maintainer"] == "Example Maintainer"
    assert captured["license"] == "MIT"
    assert captured["python_requires"] == ">=3.11"
    assert captured["project_urls"]["homepage"] == "https://example.com/project"
    assert captured["package_data"] == {"Auctor": ["py.typed"]}
    assert "mypy>=1.10" in captured["extras_require"]["dev"]


def test_py_typed_marker_ships_in_the_package():
    assert (ROOT / "python" / "src" / "Auctor" / "py.typed").is_file()
