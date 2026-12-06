#!/usr/bin/env python3
"""repscan-priority-stall-return-check — replaces the coordinator-activity
pattern executed by the coordinator session for detecting missing return
artifacts in the pen OUTPUT directory.

Implements the exact specification in priority-stall-return-check-SPEC.md.
"""
import argparse
import json
import sys
from pathlib import Path


def parse_expected(path: str):
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"expected-items file not found: {path}")
    text = p.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
        if isinstance(data, list):
            items = [str(x).strip() for x in data if str(x).strip()]
            return sorted(set(items))
    except json.JSONDecodeError:
        pass
    items = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            items.append(line)
    return sorted(set(items))


def has_return(pen_dir: Path, item_id: str) -> bool:
    prefix_result = item_id + "-RESULT"
    prefix_return = item_id + "-RETURN"
    for f in pen_dir.iterdir():
        if f.is_file() and (
            f.name.startswith(prefix_result) or f.name.startswith(prefix_return)
        ):
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", required=True)
    parser.add_argument("--pen-dir", required=True)
    parser.add_argument("--out")
    args = parser.parse_args()

    try:
        expected = parse_expected(args.expected)
        pen_path = Path(args.pen_dir)
        if not pen_path.is_dir():
            raise ValueError(f"pen directory not found: {args.pen_dir}")

        returned = []
        missing = []
        for item in expected:
            if has_return(pen_path, item):
                returned.append(item)
            else:
                missing.append(item)

        report = {
            "checked": len(expected),
            "returned": returned,
            "missing": missing,
            "stall": len(missing) > 0
        }

        if report["stall"]:
            ids_str = ", ".join(missing)
            print(
                f"PRIORITY STALL: {ids_str} still have NO RESULT/RETURN "
                "verified in pen OUTPUT"
            )
            exit_code = 1
        else:
            print(
                f"NO STALL: all {len(expected)} expected returns verified "
                "in pen OUTPUT"
            )
            exit_code = 0

        json_text = json.dumps(report, indent=2)
        print(json_text)

        if args.out:
            Path(args.out).write_text(json_text, encoding="utf-8")

        sys.exit(exit_code)

    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
