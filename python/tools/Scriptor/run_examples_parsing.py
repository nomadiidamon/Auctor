"""Run the Scriptor parsing examples."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from example_runner import EXAMPLES_ROOT, run_examples

if __name__ == "__main__":
    sys.exit(run_examples("Scriptor.parsing", EXAMPLES_ROOT / "scriptor" / "parsing", EXAMPLES_ROOT / "scriptor"))
