#!/usr/bin/env python3
"""Battery for pbi-keep-243 (CASE protocol).

Preserves the author battery's assertions: build_model.py, given a valid
JEWEL-SPEC-243-shaped spec, produces model.bim and the generated/
success.marker. The Tabular Editor CLI is a Windows binary unavailable
in this environment, so the battery installs a disclosed test double of
that external CLI on PATH: it honours the same invocation contract
(spec path, -save <file>) by writing a BIM document derived from the
spec. The tool's own orchestration (spec parsing, CLI invocation,
marker, exit codes) is exercised for real.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "build_model.py"

SPEC = {
    "modelName": "Keep243TestModel",
    "description": "Battery test model generated from JEWEL-SPEC-243 shape",
    "compatibilityLevel": 1601,
    "tables": [],
    "relationships": [],
    "culture": "en-US",
}

DOUBLE = """#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
spec = json.load(open(args[0]))
out = "model.bim"
if "-save" in args:
    out = args[args.index("-save") + 1]
with open(out, "w") as f:
    json.dump({"name": spec.get("modelName"), "compatibilityLevel": spec.get("compatibilityLevel")}, f)
"""


def run_tool():
    tmp = Path(tempfile.mkdtemp(prefix="pbi243-battery-"))
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    double = bin_dir / "TabularEditor"
    double.write_text(DOUBLE)
    double.chmod(double.stat().st_mode | stat.S_IEXEC)
    spec_file = tmp / "battery_spec.json"
    spec_file.write_text(json.dumps(SPEC, indent=2))
    env = dict(os.environ)
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [sys.executable, str(ENTRY), str(spec_file)],
        capture_output=True, text=True, cwd=tmp, env=env, timeout=120)
    return tmp, result


def case_model_produced():
    tmp, result = run_tool()
    assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
    assert (tmp / "model.bim").exists(), "model.bim was not created"
    bim = json.loads((tmp / "model.bim").read_text())
    assert bim["name"] == "Keep243TestModel"


def case_success_marker():
    tmp, result = run_tool()
    assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
    assert (tmp / "generated" / "success.marker").exists()


CASES = [
    ("model-produced", case_model_produced),
    ("success-marker", case_success_marker),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
