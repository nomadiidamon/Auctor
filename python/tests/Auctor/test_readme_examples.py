import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
READMES = [ROOT / "README.md", ROOT / "python" / "README.md"]


def _python_blocks():
    for readme in READMES:
        text = readme.read_text(encoding="utf-8")
        for index, match in enumerate(re.finditer(r"(?ms)^```python[ \t]*\n(.*?)^```[ \t]*$", text), 1):
            headings = re.findall(r"(?m)^##+ (.+?)\s*$", text[: match.start()])
            name = f"{readme.relative_to(ROOT).as_posix()}-{index}"
            yield pytest.param(match.group(1), headings[-1], id=name)


@pytest.mark.parametrize(("code", "section"), list(_python_blocks()))
def test_readme_python_examples(code, section, tmp_path):
    # Later examples may continue from the quickstart and reuse its import.
    if "Auctor(" in code and "from Auctor import Auctor" not in code:
        code = "from Auctor import Auctor\n" + code
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "python" / "src")}
    result = subprocess.run(
        [sys.executable, "-W", "error", "-c", code],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    if section == "How failures work":
        assert result.stdout.splitlines() == ["None", "not_found"]
