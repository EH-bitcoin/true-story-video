"""Build the current stable True Story Video skill using the canonical release manifest."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_open import build


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        print(f"{build(args.output)}  {args.output.name}")
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
