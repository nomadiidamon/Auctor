import importlib.util
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
EXAMPLES_DIR = REPO_ROOT / "examples" / "python" / "scriptor"
SRC_DIR = REPO_ROOT / "python" / "src"

EXAMPLES = sorted(EXAMPLES_DIR.rglob("*.py"))
NUMBERED = re.compile(r"^(?P<prefix>.+)_(?P<number>\d{2})_[a-z0-9_]+\.py$")


def test_examples_are_discovered():
    assert len(EXAMPLES) >= 80


def _needs_missing_pyyaml(example: Path, stderr: str) -> bool:
    if importlib.util.find_spec("yaml") is not None:
        return False
    # Without PyYAML, detection skips YAML, so these fail with a detection error instead.
    return example.parent.name == "yaml" or "YAML support requires PyYAML" in stderr


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: f"{path.parent.name}/{path.name}")
def test_example_runs_cleanly(example, tmp_path):
    env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}
    result = subprocess.run(
        [sys.executable, "-W", "error", str(example)],
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0 and _needs_missing_pyyaml(example, result.stderr):
        pytest.skip("example needs PyYAML")
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.strip() != ""
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: f"{path.parent.name}/{path.name}")
def test_example_has_doxygen_marker_naming_itself(example):
    lines = example.read_text(encoding="utf-8").splitlines()
    assert lines[0] == '"""'
    assert lines[1] == f"@example {example.name}"
    assert lines[2].strip() != ""


def test_examples_are_numbered_without_gaps_in_each_folder():
    numbers = defaultdict(list)
    for example in EXAMPLES:
        match = NUMBERED.match(example.name)
        assert match, f"{example.name} does not follow <prefix>_NN_name.py"
        numbers[example.parent].append((match["prefix"], int(match["number"])))

    for folder, entries in numbers.items():
        assert {prefix for prefix, _ in entries} == {entries[0][0]}, folder
        assert sorted(number for _, number in entries) == list(range(1, len(entries) + 1)), folder
