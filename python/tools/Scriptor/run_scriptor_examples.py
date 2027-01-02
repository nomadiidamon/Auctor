"""Run every Scriptor example section in order; the exit code is nonzero if any section fails."""

import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
SECTIONS = ["contract", "parsing", "json", "config", "fences", "lines", "yaml", "xml", "python", "cpp", "lua"]


def main() -> int:
    print("[Scriptor] run examples")
    failed = []
    for name in SECTIONS:
        result = subprocess.call([sys.executable, str(TOOLS_DIR / f"run_examples_{name}.py")])
        if result:
            failed.append(name)
        print()

    if failed:
        print(f"[Scriptor] sections with failures: {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"[Scriptor] all {len(SECTIONS)} example sections succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
