#!/usr/bin/env python3
"""Battery for pbi-keep-249.

Follows promotion-pipeline battery protocol exactly: one CASE line per test,
format `CASE <name> PASS|FAIL must|opt`. Exits 0 only if every must case passes.
Tests real behaviour of lint.py (exit code + report content). Falsified by
stubbing the entry point (FAIL cases would not fire violations). Remains green
when only a comment is added to lint.py.
"""
import subprocess
import json
import tempfile
import sys
from pathlib import Path


def run_lint(rules, graph):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        rules_path = td / "rules.json"
        graph_path = td / "graph.json"
        output_path = td / "report.json"

        rules_path.write_text(json.dumps(rules), encoding="utf-8")
        graph_path.write_text(json.dumps(graph), encoding="utf-8")

        cmd = [
            "python3", "lint.py",
            "--rules", str(rules_path),
            "--graph", str(graph_path),
            "--output", str(output_path)
        ]

        result = subprocess.run(
            cmd,
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=15
        )

        try:
            report = json.loads(output_path.read_text(encoding="utf-8")) if output_path.exists() else {}
        except Exception:
            report = {}

        return result.returncode, report, (result.stdout + result.stderr)


def case_clean_report():
    rules = {
        "version": "2026-12-05",
        "approved_colors": ["#0078D4", "#FFFFFF", "#000000"],
        "top_nav": {"required": True},
        "slicer": {"required_zone": "right"}
    }
    graph = {
        "report_id": "clean-001",
        "pages": [{
            "name": "Overview",
            "visuals": [
                {"id": "topnav", "type": "navigation", "position": {"zone": "top"}},
                {"id": "slicer1", "type": "slicer", "position": {"zone": "right"}, "formatting": {"fontColor": "#0078D4"}}
            ]
        }]
    }
    rc, report, _ = run_lint(rules, graph)
    violations = report.get("violations", [])
    if rc == 0 and report.get("passed") is True and len(violations) == 0:
        print("CASE clean-report PASS must")
        return True
    print("CASE clean-report FAIL must")
    return False


def case_no_top_nav():
    rules = {
        "version": "2026-12-05",
        "approved_colors": ["#0078D4"],
        "top_nav": {"required": True},
        "slicer": {"required_zone": "right"}
    }
    graph = {
        "report_id": "no-nav-001",
        "pages": [{
            "name": "BadPage",
            "visuals": [
                {"id": "slicer1", "type": "slicer", "position": {"zone": "right"}, "formatting": {"fontColor": "#0078D4"}}
            ]
        }]
    }
    rc, report, _ = run_lint(rules, graph)
    violations = report.get("violations", [])
    has_violation = any(v.get("rule") == "top-navigation" for v in violations)
    if rc != 0 and has_violation:
        print("CASE no-top-nav PASS must")
        return True
    print("CASE no-top-nav FAIL must")
    return False


def case_misplaced_slicer():
    rules = {
        "version": "2026-12-05",
        "approved_colors": ["#0078D4"],
        "top_nav": {"required": True},
        "slicer": {"required_zone": "right"}
    }
    graph = {
        "report_id": "left-slicer-001",
        "pages": [{
            "name": "Page1",
            "visuals": [
                {"id": "nav1", "type": "navigation", "position": {"zone": "top"}},
                {"id": "slicer1", "type": "slicer", "position": {"zone": "left"}, "formatting": {"fontColor": "#0078D4"}}
            ]
        }]
    }
    rc, report, _ = run_lint(rules, graph)
    violations = report.get("violations", [])
    has_violation = any(v.get("rule") == "slicer-position" for v in violations)
    if rc != 0 and has_violation:
        print("CASE misplaced-slicer PASS must")
        return True
    print("CASE misplaced-slicer FAIL must")
    return False


def case_unapproved_color():
    rules = {
        "version": "2026-12-05",
        "approved_colors": ["#0078D4"],
        "top_nav": {"required": True},
        "slicer": {"required_zone": "right"}
    }
    graph = {
        "report_id": "bad-color-001",
        "pages": [{
            "name": "Page1",
            "visuals": [
                {"id": "nav1", "type": "navigation", "position": {"zone": "top"}},
                {"id": "slicer1", "type": "slicer", "position": {"zone": "right"}, "formatting": {"fontColor": "#FF0000"}}
            ]
        }]
    }
    rc, report, _ = run_lint(rules, graph)
    violations = report.get("violations", [])
    has_violation = any(v.get("rule") == "approved-colors" for v in violations)
    if rc != 0 and has_violation:
        print("CASE unapproved-color PASS must")
        return True
    print("CASE unapproved-color FAIL must")
    return False


def case_slicer_no_position():
    rules = {
        "version": "2026-12-05",
        "approved_colors": ["#0078D4"],
        "top_nav": {"required": True},
        "slicer": {"required_zone": "right"}
    }
    graph = {
        "report_id": "no-pos-001",
        "pages": [{
            "name": "Page1",
            "visuals": [
                {"id": "nav1", "type": "navigation", "position": {"zone": "top"}},
                {"id": "slicer1", "type": "slicer", "position": None, "formatting": {"fontColor": "#0078D4"}}
            ]
        }]
    }
    rc, report, _ = run_lint(rules, graph)
    violations = report.get("violations", [])
    has_violation = any(v.get("actual") == "no-position-data" for v in violations)
    if rc != 0 and has_violation:
        print("CASE slicer-no-position PASS must")
        return True
    print("CASE slicer-no-position FAIL must")
    return False


def main():
    cases = [
        case_clean_report,
        case_no_top_nav,
        case_misplaced_slicer,
        case_unapproved_color,
        case_slicer_no_position,
    ]
    passed = [case() for case in cases]
    if all(passed):
        sys.exit(0)
    sys.exit(1)


if __name__ == "__main__":
    main()
