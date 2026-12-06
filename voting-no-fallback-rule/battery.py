#!/usr/bin/env python3
"""Battery for voting-no-fallback-rule (CASE protocol).

Preserves the author battery's three behaviour tests; python ->
sys.executable (no `python` on this VM). The voter identifiers in the
fixtures are the structural data values the validator compares against.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).parent

def run_validation(config):
    with tempfile.TemporaryDirectory() as tmpdir:
        inp = Path(tmpdir)/"routing-index.json"
        inp.write_text(json.dumps(config, indent=2))
        r = subprocess.run([sys.executable, "validate.py", str(inp)], cwd=HERE,
                           capture_output=True, text=True, check=False)
        report_path = HERE/"compliance-report.json"
        if report_path.exists():
            report = json.loads(report_path.read_text()); report_path.unlink()
            return {"returncode": r.returncode, "report": report,
                    "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}
        return {"returncode": r.returncode, "error": "No compliance-report.json produced"}

def t_compliant():
    res = run_validation({
        "fallback_routes": [{"primary": "Elon", "fallback": "Cami",
                             "applies_to": ["checking", "authoring", "transport"],
                             "excludes": ["voting"]}],
        "work_types": [{"type": "voting", "dispatcher": "independent-ballot", "has_fallback": False},
                       {"type": "checking", "has_fallback": True}]})
    assert res["returncode"] == 0, f"Expected pass, got {res['returncode']}"
    assert res["report"]["compliant"] is True
    assert len(res["report"]["violations"]) == 0

def t_violation_route():
    res = run_validation({
        "fallback_routes": [{"primary": "Elon", "fallback": "Cami",
                             "applies_to": ["*"], "excludes": []}],
        "work_types": [{"type": "voting", "has_fallback": False}]})
    assert res["returncode"] != 0
    assert res["report"]["compliant"] is False
    assert any("EXCLUDES voting" in v for v in res["report"]["violations"])

def t_violation_flag():
    res = run_validation({"fallback_routes": [],
                          "work_types": [{"type": "voting", "has_fallback": True}]})
    assert res["returncode"] != 0
    assert res["report"]["compliant"] is False
    assert any("has_fallback=True" in v for v in res["report"]["violations"])

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("compliant-index-accepted", t_compliant),
          case("fallback-reaching-voting-rejected", t_violation_route),
          case("explicit-has-fallback-rejected", t_violation_flag)]
    sys.exit(0 if all(ok) else 1)
