# Battery generated from the tool manifest (2026-11-29).
# Permanent battery for this tool; validated by the pipeline harness
# (mutation differential) at promotion. Generation provenance is
# recorded in the promotion battery report, not in this file.
#!/usr/bin/env python3
"""
Battery test suite for grok_ledger.py

Protocol:
- Runs with cwd = tool directory.
- Invokes the tool via subprocess with deterministic temp files and env overrides.
- Prints one line per case: CASE <name> PASS|FAIL must|opt
- Exits 0 only if all 'must' cases PASS, otherwise 1.
"""

import os
import sys
import subprocess
import tempfile
import json
from pathlib import Path
from datetime import datetime

TOOL_ENTRY = "grok_ledger.py"
ENV_LEDGER = "SPEND_LEDGER_FILE"
ENV_CAP = "SPEND_LEDGER_CAP_USD"
ENV_INFLECTION = "SPEND_LEDGER_INFLECTION_USD"

# ----------------------------------------------------------------------
# Helper to run the tool
def run_tool(args, env, cwd):
    """Run the tool with given args list, environment and cwd.
    Returns (returncode, stdout, stderr)."""
    proc = subprocess.run(
        [sys.executable, TOOL_ENTRY] + args,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


# ----------------------------------------------------------------------
# Test cases definitions
class Case:
    def __init__(self, name, must, func):
        self.name = name
        self.must = must  # bool: True => must pass
        self.func = func  # function returning (passed:bool, message:str)

def main():
    cwd = Path.cwd()
    # Create a temporary directory for ledger file
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        ledger_path = td_path / "test-ledger.jsonl"

        # Base environment for all cases
        base_env = os.environ.copy()
        base_env[ENV_LEDGER] = str(ledger_path)
        # Use a low cap to make brake tests predictable
        base_env[ENV_CAP] = "10.0"
        base_env[ENV_INFLECTION] = "5.0"

        # Determine current month string for report arguments
        current_month = datetime.utcnow().strftime("%Y-%m")

        # ------------------------------------------------------------------
        # Define case functions
        def case_record_success():
            rc, out, err = run_tool(
                ["record", "--route", "alpha", "--passes", "1", "--cost", "1.0"],
                base_env,
                cwd,
            )
            passed = rc == 0 and "RECORDED" in out
            return passed, out + err

        def case_report_correct():
            rc, out, err = run_tool(
                ["report", "--month", current_month],
                base_env,
                cwd,
            )
            # Expect route line and total cost 1.0
            expected_route = "ROUTE alpha passes=1 cost=1.0000"
            expected_total = "TOTAL passes=1 cost=1.0000"
            passed = rc == 0 and expected_route in out and expected_total in out
            return passed, out + err

        def case_brake_burn():
            rc, out, err = run_tool(
                ["brake"],
                base_env,
                cwd,
            )
            # total=1.0 < inflection(5.0) => BURN, exit 0
            passed = rc == 0 and "BRAKE GO" in out
            return passed, out + err

        def case_brake_trickle():
            # Add record to push total above inflection but below cap (e.g., +5)
            run_tool(
                ["record", "--route", "beta", "--passes", "1", "--cost", "5.0"],
                base_env,
                cwd,
            )
            rc, out, err = run_tool(
                ["brake"],
                base_env,
                cwd,
            )
            # total now 6.0 >= inflection 5.0 and < cap 10.0 => TRICKLE
            passed = rc == 0 and "BRAKE TRICKLE" in out
            return passed, out + err

        def case_brake_deny():
            # Add record to push total over cap (e.g., +5 more => total 11)
            run_tool(
                ["record", "--route", "gamma", "--passes", "1", "--cost", "5.0"],
                base_env,
                cwd,
            )
            rc, out, err = run_tool(
                ["brake"],
                base_env,
                cwd,
            )
            # Should deny, exit code 1
            passed = rc == 1 and "BRAKE DENY" in out
            return passed, out + err

        def case_no_arguments():
            rc, out, err = run_tool([], base_env, cwd)
            # argparse should exit non-zero (usually 2)
            passed = rc != 0
            return passed, out + err

        def case_negative_passes():
            rc, out, err = run_tool(
                ["record", "--route", "bad", "--passes", "-1", "--cost", "1.0"],
                base_env,
                cwd,
            )
            # Should return 2 and print error about passes
            passed = rc == 2 and "passes must be >= 0" in err
            return passed, out + err

        def case_idempotent_record():
            # Clean ledger first
            ledger_path.unlink(missing_ok=True)
            # First record
            run_tool(
                ["record", "--route", "dup", "--passes", "1", "--cost", "2.0"],
                base_env,
                cwd,
            )
            # Second identical record
            run_tool(
                ["record", "--route", "dup", "--passes", "1", "--cost", "2.0"],
                base_env,
                cwd,
            )
            # Report should show total cost 4.0 and passes 2
            rc, out, err = run_tool(
                ["report", "--month", current_month],
                base_env,
                cwd,
            )
            expected_route = "ROUTE dup passes=2 cost=4.0000"
            expected_total = "TOTAL passes=2 cost=4.0000"
            passed = rc == 0 and expected_route in out and expected_total in out
            return passed, out + err

        # ------------------------------------------------------------------
        # Assemble cases (all are 'must')
        cases = [
            Case("record_success", True, case_record_success),
            Case("report_correct", True, case_report_correct),
            Case("brake_burn", True, case_brake_burn),
            Case("brake_trickle", True, case_brake_trickle),
            Case("brake_deny", True, case_brake_deny),
            Case("no_arguments", True, case_no_arguments),
            Case("negative_passes", True, case_negative_passes),
            Case("idempotent_record", True, case_idempotent_record),
        ]

        overall_success = True
        for case in cases:
            try:
                passed, msg = case.func()
            except Exception as e:
                passed = False
                msg = f"Exception: {e}"
            status = "PASS" if passed else "FAIL"
            kind = "must" if case.must else "opt"
            print(f"CASE {case.name} {status} {kind}")
            if case.must and not passed:
                overall_success = False

        sys.exit(0 if overall_success else 1)


if __name__ == "__main__":
    main()
