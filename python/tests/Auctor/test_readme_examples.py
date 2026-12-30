import os
import re
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("readme", [ROOT / "README.md", ROOT / "python" / "README.md"])
@pytest.mark.parametrize("section", ["Quickstart", "How failures work"])
def test_readme_python_examples(readme, section, tmp_path):
    text = readme.read_text(encoding="utf-8")
    match = re.search(
        rf"(?ms)^## {re.escape(section)}\s*$.*?^```python\s*\n(.*?)^```\s*$",
        text,
    )
    assert match is not None, f"No Python example in {readme.name}: {section}"
    code = match.group(1)
    if section == "How failures work" and "from Auctor import Auctor" not in code:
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