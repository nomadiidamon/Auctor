"""Run the Stylus Colors examples."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from example_runner import EXAMPLES_ROOT, run_examples

if __name__ == "__main__":
    sys.exit(run_examples("Stylus.Colors", EXAMPLES_ROOT / "stylus" / "colors", EXAMPLES_ROOT / "stylus"))
