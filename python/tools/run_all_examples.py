"""Run every Auctor Python example (Auctor, Runtime, Livy, Carmen, Scriptor, Stylus).

The exit code is nonzero if any module fails.
"""

import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
RUNNERS = {
    "Auctor": "Auctor/run_examples.py",
    "Runtime": "Runtime/run_examples.py",
    "Livy": "Livy/run_examples.py",
    "Carmen": "Carmen/run_examples.py",
    "Scriptor": "Scriptor/run_scriptor_examples.py",
    "Stylus": "Stylus/run_examples.py",
}


def main() -> int:
    print("[Auctor] run all examples")
    failed = []
    for name, runner in RUNNERS.items():
        if subprocess.call([sys.executable, str(TOOLS_DIR / runner)]):
            failed.append(name)
        print()

    if failed:
        print(f"[Auctor] modules with failures: {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"[Auctor] all {len(RUNNERS)} example modules succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
