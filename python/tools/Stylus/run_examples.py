"""Run every Stylus example section in order; the exit code is nonzero if any section fails."""

import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
SECTIONS = ["Colors", "Spinner", "Prompt", "TTY"]


def main() -> int:
    print("[Stylus] run examples")
    failed = []
    for name in SECTIONS:
        result = subprocess.call([sys.executable, str(TOOLS_DIR / name / "run_examples.py")])
        if result:
            failed.append(name)
        print()

    if failed:
        print(f"[Stylus] sections with failures: {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"[Stylus] all {len(SECTIONS)} example sections succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
