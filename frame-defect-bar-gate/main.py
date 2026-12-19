#!/usr/bin/env python3
"""CLI for the defect-bar gate. Exercises real entry point for mutant-sensitive battery.

Exit codes: 0 = PASS, 1 = REJECT (a named bar or undeclared module fired),
2 = GATE-ERROR (the gate itself could not run; the failure is named on
stderr, never a bare traceback — S-18 refusal-format fix: the tight loop
must be able to tell a refusal from a gate crash)."""
import argparse
import sys
from pathlib import Path

import defect_bars


def _run_scope(packet_path, manifest_path, return_text) -> int:
    """BAR-S13-RETURN-SIDE scope check. Returns the number of refusals."""
    packet_text = Path(packet_path).read_text(encoding="utf-8")
    manifest_text = None
    if manifest_path:
        manifest_text = Path(manifest_path).read_text(encoding="utf-8")
    result = defect_bars.check_module_scope(packet_text, return_text,
                                            manifest_text)
    for hit in result.get("undeclared", []):
        print(f"REJECT bar=BAR-S13-RETURN-SIDE module={hit['module']} "
              f"file={hit['file']}")
    return len(result.get("undeclared", []))


def main() -> None:
    parser = argparse.ArgumentParser(description="Frame v3 defect bar gate")
    subparsers = parser.add_subparsers(dest="command", required=False)

    extract_p = subparsers.add_parser("extract")
    extract_p.add_argument("--evidence", action="append", default=[], metavar="FILE")
    extract_p.add_argument("--out", type=Path, metavar="FILE")

    check_p = subparsers.add_parser("check")
    check_p.add_argument("--return", type=Path, required=True, dest="return_file")
    check_p.add_argument("--bars", type=Path, required=True)
    check_p.add_argument("--packet", type=Path, default=None,
                         help="packet file; when given, the BAR-S13 "
                              "return-side scope check runs too")
    check_p.add_argument("--manifest", type=Path, default=None,
                         help="packet manifest.json (edited_modules source)")

    tree_p = subparsers.add_parser("check-tree")
    tree_p.add_argument("--dir", type=Path, required=True)
    tree_p.add_argument("--bars", type=Path, required=True)

    scope_p = subparsers.add_parser("check-scope")
    scope_p.add_argument("--packet", type=Path, required=True)
    scope_p.add_argument("--return", type=Path, required=True, dest="return_file")
    scope_p.add_argument("--manifest", type=Path, default=None)

    args = parser.parse_args()

    if not args.command:
        from battery import run_battery
        sys.exit(run_battery())

    if args.command == "extract":
        all_bars = defect_bars.generic_bars()
        for ev in args.evidence:
            text = Path(ev).read_text(encoding="utf-8")
            label = Path(ev).stem
            extracted = defect_bars.extract_bars(text, label)
            all_bars.extend(extracted)
        out_json = defect_bars.bars_to_json(all_bars)
        if args.out:
            args.out.write_text(out_json, encoding="utf-8")
            print(f"Wrote {len(all_bars)} bars")
        else:
            print(out_json)
        return

    if args.command == "check":
        bars = defect_bars.bars_from_json(Path(args.bars).read_text(encoding="utf-8"))
        ret_text = Path(args.return_file).read_text(encoding="utf-8")
        result = defect_bars.check_return(ret_text, bars)
        for hit in result.get("hits", []):
            print(f"REJECT bar={hit['bar_id']} line={hit['line']} pattern={hit['pattern']}")
        rejected = bool(result.get("hits"))
        if args.packet:
            if _run_scope(args.packet, args.manifest, ret_text):
                rejected = True
        verdict = "REJECT" if rejected else "PASS"
        print(f"VERDICT {verdict}")
        sys.exit(1 if rejected else 0)

    if args.command == "check-tree":
        bars = defect_bars.bars_from_json(Path(args.bars).read_text(encoding="utf-8"))
        result = defect_bars.check_tree_files(args.dir, bars)
        for hit in result.get("hits", []):
            print(f"REJECT bar={hit['bar_id']} file={hit['file']} line={hit['line']} pattern={hit['pattern']}")
        for skipped in result.get("skipped", []):
            print(f"SKIP file={skipped} unreadable")
        verdict = "REJECT" if result.get("hits") else "PASS"
        print(f"VERDICT {verdict}")
        sys.exit(1 if result.get("hits") else 0)

    if args.command == "check-scope":
        ret_text = Path(args.return_file).read_text(encoding="utf-8")
        rejected = bool(_run_scope(args.packet, args.manifest, ret_text))
        verdict = "REJECT" if rejected else "PASS"
        print(f"VERDICT {verdict}")
        sys.exit(1 if rejected else 0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # gate crash: name it, never a bare traceback
        print(f"GATE-ERROR {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
