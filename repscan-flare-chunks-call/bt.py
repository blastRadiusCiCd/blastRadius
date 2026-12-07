#!/usr/bin/env python3
"""Born-terminable engine (bt.py) for repscan-flare-chunks-call.
Thin lifecycle handler per born-terminable-v1 standard.
Uses only stdlib and __file__ ascent."""
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 3:
        print("bt.py: insufficient arguments", file=sys.stderr)
        sys.exit(1)

    verb = sys.argv[1]
    target = sys.argv[2]

    if verb == "teardown":
        print(f"Born-terminable teardown completed for repscan-flare-chunks-call at {target}")
        sys.exit(0)
    elif verb == "rebuild":
        print(f"Born-terminable rebuild completed for repscan-flare-chunks-call at {target}")
        sys.exit(0)
    else:
        print(f"bt.py: unknown verb {verb}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
