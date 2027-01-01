"""Run the README virtual-environment install commands against this checkout."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SECTION = "Use an environment instead of a system-wide install"

# The install downloads build requirements, so it only runs in CI or on request.
pytestmark = pytest.mark.skipif(not os.environ.get("CI"), reason="needs network; set CI=1 to run")

if sys.platform == "win32":
    SHELLS = [("powershell", "powershell"), ("bat", "cmd")]
else:
    SHELLS = [("sh", "bash")]


@pytest.mark.parametrize("readme", [ROOT / "README.md", ROOT / "python" / "README.md"])
@pytest.mark.parametrize(("language", "shell"), SHELLS)
def test_readme_environment_install(readme, language, shell, tmp_path):
    text = readme.read_text(encoding="utf-8")
    section = re.search(rf"(?ms)^### {SECTION}\s*$(.*?)(?=^## )", text).group(1)
    commands = re.search(rf"(?ms)^```{language}\s*\n(.*?)^```", section).group(1).splitlines()
    # Install this checkout in place of the published distribution.
    checkout = tmp_path / "checkout"
    shutil.copytree(ROOT / "python", checkout / "python", ignore=shutil.ignore_patterns("build", "*.egg-info", "tests"))
    shutil.copy(ROOT / "project.ini", checkout)
    commands = [command.replace("auctor-utils", "./checkout/python") for command in commands]
    commands.append('python -c "import sys, Auctor; print(sys.prefix); print(Auctor.__file__)"')

    if shell == "powershell":
        script = "$ErrorActionPreference = 'Stop'\n" + "\n".join(commands) + "\nexit $LASTEXITCODE\n"
        path = tmp_path / "install.ps1"
        runner = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(path)]
    elif shell == "cmd":
        # `call` keeps the batch script running after activate.bat.
        lines = [f"call {command} || exit /b 1" for command in commands]
        script = "@echo off\n" + "\n".join(lines) + "\n"
        path = tmp_path / "install.bat"
        runner = ["cmd", "/c", str(path)]
    else:
        script = "set -e\n" + "\n".join(commands) + "\n"
        path = tmp_path / "install.sh"
        runner = ["bash", str(path)]
    path.write_text(script, encoding="utf-8")
    environment = {name: value for name, value in os.environ.items() if name not in ("PYTHONPATH", "VIRTUAL_ENV")}

    result = subprocess.run(runner, cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=600)

    assert result.returncode == 0, result.stdout + result.stderr
    prefix, module = result.stdout.strip().splitlines()[-2:]
    assert Path(prefix).resolve() == (tmp_path / ".venv").resolve()
    assert Path(module).resolve().is_relative_to((tmp_path / ".venv").resolve())
