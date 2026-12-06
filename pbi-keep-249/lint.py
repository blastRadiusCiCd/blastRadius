#!/usr/bin/env python3
"""pbi-keep-249 — House style lint for Power BI reports.

Enforces:
- Top navigation element on every page
- All slicer visuals in the right-hand zone
- Every color token present in the approved list from the rule set

Implements JEWEL-SPEC-249 exactly. Consumes parsed graph (item 241). Stdlib only.
Exits 0 only on fully clean report; exits non-zero on any violation.
"""
import sys
import json
import argparse
import hashlib
from pathlib import Path
from datetime import datetime, timezone


def load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: failed to parse {p}: {e}", file=sys.stderr)
        sys.exit(2)


def main():
    parser = argparse.ArgumentParser(description="Power BI house-style linter (pbi-keep-249)")
    parser.add_argument("--rules", type=Path, required=True, help="Versioned rule set")
    parser.add_argument("--graph", type=Path, required=True, help="Parsed report graph (item 241)")
    parser.add_argument("--output", type=Path, default=Path("lint-report.json"), help="Output report path")
    args = parser.parse_args()

    if not args.rules.is_file():
        print("FAIL rules file missing", file=sys.stderr)
        sys.exit(1)
    if not args.graph.is_file():
        print("FAIL graph file missing", file=sys.stderr)
        sys.exit(1)

    rules = load_json(args.rules)
    graph = load_json(args.graph)
    graph_hash = hashlib.sha256(args.graph.read_bytes()).hexdigest()[:16]

    print(f"LINT-START rules-version={rules.get('version','?')} graph-hash={graph_hash} pages={len(graph.get('pages',[]))}")

    violations = []
    pages_checked = 0
    visuals_checked = 0
    approved = set(rules.get("approved_colors", []))
    required_slicer_zone = rules.get("slicer", {}).get("required_zone", "right")
    require_top_nav = rules.get("top_nav", {}).get("required", True)

    for page in graph.get("pages", []):
        pages_checked += 1
        page_name = page.get("name", "unnamed-page")

        nav_found = any(
            v.get("type") == "navigation" and
            isinstance(v.get("position"), dict) and
            v["position"].get("zone") == "top"
            for v in page.get("visuals", [])
        )

        if not nav_found and require_top_nav:
            violations.append({
                "rule": "top-navigation",
                "page": page_name,
                "visual": "page-level",
                "actual": "missing",
                "expected": "top navigation element"
            })

        for visual in page.get("visuals", []):
            visuals_checked += 1
            vid = visual.get("id", "unknown")
            vtype = visual.get("type", "")
            pos = visual.get("position") or {}
            zone = pos.get("zone") if isinstance(pos, dict) else None

            if vtype == "slicer":
                if zone is None:
                    violations.append({
                        "rule": "slicer-position",
                        "page": page_name,
                        "visual": vid,
                        "actual": "no-position-data",
                        "expected": required_slicer_zone
                    })
                elif zone != required_slicer_zone:
                    violations.append({
                        "rule": "slicer-position",
                        "page": page_name,
                        "visual": vid,
                        "actual": zone,
                        "expected": required_slicer_zone
                    })

            # Color extraction from common formatting locations
            fmt = visual.get("formatting") or visual.get("properties", {}).get("formatting") or {}
            if isinstance(fmt, dict):
                for key in ("fontColor", "fillColor", "backgroundColor", "borderColor", "color"):
                    color = fmt.get(key)
                    if color and color not in approved:
                        violations.append({
                            "rule": "approved-colors",
                            "page": page_name,
                            "visual": vid,
                            "actual": color,
                            "expected": "approved token from rule set"
                        })

    report = {
        "rule_version": rules.get("version"),
        "graph_hash": graph_hash,
        "pages_checked": pages_checked,
        "visuals_checked": visuals_checked,
        "violations": violations,
        "passed": len(violations) == 0,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Runtime log (declared artifact)
    log_dir = Path.home() / "workspace" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "pbi-keep-249.log"
    log_line = (f"{datetime.now(timezone.utc).isoformat()} pbi-keep-249 "
                f"report={graph.get('report_id','unknown')} pages={pages_checked} "
                f"violations={len(violations)} passed={report['passed']}\n")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(log_line)

    print(f"LINT-FINISH violations={len(violations)} passed={report['passed']}")
    if violations:
        for v in violations[:8]:
            print(f"  {v['rule'].upper()}: page={v['page']} visual={v['visual']} actual={v['actual']}")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
