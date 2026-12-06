#!/usr/bin/env python3
"""Battery for maintenance-fix-5-dispatch-unification per promotion pipeline
protocol. Prints exactly one CASE line per named case. All must cases pass
only when real behavioural assertions on the unified dispatch hold. The
battery fails if the entry point is stubbed and remains green when only a
comment is appended."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from maintenance_actor import Episode

RESULTS = []


def case(name, passed, must=True):
    status = "PASS" if passed else "FAIL"
    kind = "must" if must else "opt"
    print(f"CASE {name} {status} {kind}")
    if must:
        RESULTS.append(bool(passed))
    return passed


# tool_invokable
log_path = None
original_content = ""
try:
    workspace = Path(__file__).resolve().parents[2]
    log_path = workspace / "maintenance-fix-5.log"
    original_content = log_path.read_text() if log_path.exists() else ""

    proc = subprocess.run([sys.executable, "main.py"],
                          cwd=str(HERE),
                          capture_output=True,
                          text=True,
                          timeout=30)
    rc_ok = proc.returncode == 0
    log_exists = log_path.exists() and log_path.stat().st_size > 100
    output = (proc.stdout + proc.stderr + (log_path.read_text() if log_path.exists() else ""))
    has_key_lines = ("Tool invoked successfully" in output and
                     "repaired_via_missing_trigger_GRT-013" in output)
    case("tool_invokable", rc_ok and log_exists and has_key_lines)
except Exception:
    case("tool_invokable", False)

log_content = log_path.read_text() if log_path is not None and log_path.exists() else ""
full_output = (proc.stdout + proc.stderr if 'proc' in locals() else "") + log_content

# missing_trigger_via_run
has_branch = "missing_trigger branch taken" in full_output
has_result = "repaired_via_missing_trigger_GRT-013" in full_output
case("missing_trigger_via_run", has_branch and has_result)

# dispatch_keyed_by_subcause
def drive(sub_cause, cls_val):
    manifest = {
        "cls": cls_val,
        "sub_cause": sub_cause,
        "trigger": None,
        "repair_code": "GRT-013",
        "kind": "wire",
        "source": "manifest"
    }
    ep = Episode(manifest)
    result = ep.run()
    log = ep.get_log()
    return (result == "repaired_via_missing_trigger_GRT-013" and
            "class advisory" in log and
            f"sub_cause={sub_cause}" in log)

identical = drive("missing_trigger", "MISSING_CAPABILITY") and drive("missing_trigger", "OPERATIONAL")
case("dispatch_keyed_by_subcause", identical)

# unimplemented_subcause_fails_loudly
manifest = {
    "cls": "UNKNOWN",
    "sub_cause": "planted_unimplemented"
}
ep = Episode(manifest)
result = ep.run()
log = ep.get_log()
loud = ("no repair implemented for sub_cause=planted_unimplemented" in log and
        "no_repair_implemented:planted_unimplemented" in result and
        "closed_as_build_item" not in log and
        "closed_as_build_item" not in result)
case("unimplemented_subcause_fails_loudly", loud)

# unified_dispatch_table
def test_handler(sub_cause, expected_result, expected_snippet):
    manifest = {
        "cls": "OPERATIONAL",
        "sub_cause": sub_cause
    }
    if sub_cause == "missing_trigger":
        manifest.update({
            "trigger": None, "repair_code": "GRT-013",
            "kind": "wire", "source": "manifest"})
    ep = Episode(manifest)
    result = ep.run()
    log = ep.get_log()
    return (result == expected_result and expected_snippet in log)

handlers_ok = (
    test_handler("bootcamp_rejection",
                 "repaired_via_bootcamp_rejection_GRT-015",
                 "do_repair for bootcamp_rejection (GRT-015)") and
    test_handler("launch_env_repair",
                 "repaired_via_launch_env_repair",
                 "do_repair for launch_env_repair") and
    test_handler("restart_daemon",
                 "repaired_via_restart_daemon",
                 "do_repair for restart_daemon")
)
case("unified_dispatch_table", handlers_ok)

# Restore original log content (never truncate or discard pre-existing content)
if log_path is not None:
    log_path.write_text(original_content)

print(f"\n{sum(1 for x in RESULTS if x)}/{len(RESULTS)} must cases pass")
sys.exit(0 if all(RESULTS) else 1)
