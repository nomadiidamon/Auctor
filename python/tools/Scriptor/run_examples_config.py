"""Run the Scriptor config examples (facade, JSON, INI, and ENV)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from example_runner import EXAMPLES_ROOT, run_examples

if __name__ == "__main__":
    sys.exit(run_examples("Scriptor.config", EXAMPLES_ROOT / "scriptor" / "config", EXAMPLES_ROOT / "scriptor"))
