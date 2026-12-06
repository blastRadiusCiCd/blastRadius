#!/usr/bin/env python3
"""Autofeeder Fix Free Results Automation (AF-FIX-3)

Consumes free-results.jsonl files produced by the free-tier
adapters, produces a deduplicated canonical results/free-results.jsonl,
and records S12 completion. Uses only stdlib. Designed to be invoked
by the born-terminable rebuild machinery.
"""

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="AF-FIX-3 free-results consolidator")
    parser.add_argument(
        "--adapter-dir",
        type=Path,
        default=Path("adapter_outputs"),
        help="Directory containing adapter free-results.jsonl files",
    )
    parser.add_argument(
        "--ladder-root",
        type=Path,
        default=Path("."),
        help="Root of the ladder working tree",
    )
    args = parser.parse_args()

    ladder_root: Path = args.ladder_root.resolve()
    adapter_dir: Path = args.adapter_dir.resolve()

    out_dir = ladder_root / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    free_results_path = out_dir / "free-results.jsonl"
    state_dir = ladder_root / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    s12_marker = state_dir / "S12.complete"

    # Discover all free-results.jsonl files produced by adapters
    jsonl_files = sorted(adapter_dir.rglob("free-results.jsonl"))
    if not jsonl_files:
        print("ERROR: No free-results.jsonl files found under adapter directory", file=sys.stderr)
        return 1

    lines = []
    seen = set()
    for f in jsonl_files:
        print(f"Processing {f.relative_to(adapter_dir.parent)}")
        with open(f, encoding="utf-8") as fh:
            for raw_line in fh:
                line = raw_line.strip()
                if line and line not in seen:
                    seen.add(line)
                    lines.append(line)

    with open(free_results_path, "w", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line + "\n")

    s12_marker.touch()

    print(f"Success: wrote {len(lines)} unique result line(s) to {free_results_path}")
    print(f"S12 recorded at {s12_marker}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
