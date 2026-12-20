import os
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[3]
GUIDES = REPO_ROOT / "examples" / "python" / "guides"
SRC_DIR = REPO_ROOT / "python" / "src"


@pytest.mark.parametrize("example", sorted(GUIDES.glob("*.py")), ids=lambda path: path.name)
def test_guide_runs_cleanly(example, tmp_path):
    env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}
    result = subprocess.run(
        [sys.executable, "-W", "error", str(example)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
