"""Shared runner for the Scriptor example scripts; each run_examples_*.py wraps one section."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PYTHON_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = PYTHON_DIR.parent
EXAMPLES_DIR = REPO_ROOT / "examples" / "python" / "scriptor"
SRC_DIR = PYTHON_DIR / "src"
TIMEOUT_SECONDS = 60


def run_examples(section: str) -> int:
    """Run every example under one section folder and return nonzero if any fail."""
    print(f"[Scriptor.{section}] run examples")
    section_dir = EXAMPLES_DIR / section
    examples = sorted(section_dir.rglob("*.py"))
    if not examples:
        print(f"no examples found in {section_dir}", file=sys.stderr)
        return 1

    # Put the workspace sources first so an installed copy of Auctor never shadows them.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(SRC_DIR), os.environ.get("PYTHONPATH")]))}
    failed: list[Path] = []
    with tempfile.TemporaryDirectory() as workdir:
        for example in examples:
            relative = example.relative_to(EXAMPLES_DIR)
            print(f"\n--- {relative.as_posix()}")
            sys.stdout.flush()
            try:
                result = subprocess.run(
                    [sys.executable, str(example)],
                    cwd=workdir,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    timeout=TIMEOUT_SECONDS,
                )
            except subprocess.TimeoutExpired:
                print(f"timed out after {TIMEOUT_SECONDS}s", file=sys.stderr)
                failed.append(relative)
                continue
            if result.returncode != 0:
                print(f"exited with code {result.returncode}", file=sys.stderr)
                failed.append(relative)

    print(f"\n[Scriptor.{section}] {len(examples) - len(failed)}/{len(examples)} examples succeeded")
    for relative in failed:
        print(f"  failed: {relative.as_posix()}", file=sys.stderr)
    return 1 if failed else 0
