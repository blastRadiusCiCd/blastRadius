#!/usr/bin/env python3
"""Battery for repscan-ymfm-door-recovery-autostart-check (CASE protocol).

The entry reads two absolute paths (/run/ymfm/door_recovery_state.json
and /var/log/ymfm/activity.log). The branch cases unit-test the real
check logic with the module's Path factory redirected at fixture
files; the CLI case asserts the printed status token and its exit
code agree.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent
STATE_ABS = "/run/ymfm/door_recovery_state.json"
LOG_ABS = "/var/log/ymfm/activity.log"
REAL_PATH = Path


def load_check_with_fixtures(tmp: Path):
    """Import check.py with its Path lookups redirected into tmp."""
    spec = importlib.util.spec_from_file_location(
        "door_check", ROOT / "check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mapping = {
        STATE_ABS: tmp / "door_recovery_state.json",
        LOG_ABS: tmp / "activity.log",
    }

    def fake_path(p):
        return mapping.get(str(p), REAL_PATH(p))

    mod.Path = fake_path
    return mod


def status_for(state):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        if state is not None:
            target = tmp / "door_recovery_state.json"
            if isinstance(state, str):
                target.write_text(state)
            else:
                target.write_text(json.dumps(state))
        mod = load_check_with_fixtures(tmp)
        return mod.check_door_recovery_autostart()


def case_no_state_file():
    assert status_for(None) == "NO_STATE_FILE"


def case_recovery_required():
    state = {"door_recovery_needed": True, "autostart_enabled": True}
    assert status_for(state) == "AUTOSTART_RECOVERY_REQUIRED"


def case_recovery_manual():
    state = {"door_recovery_needed": True, "autostart_enabled": False}
    assert status_for(state) == "RECOVERY_NEEDED_MANUAL"


def case_healthy():
    state = {"door_recovery_needed": False, "autostart_enabled": True}
    assert status_for(state) == "HEALTHY"


def case_corrupt_state():
    assert status_for("{invalid json") == "STATE_CORRUPT"


def case_cli_contract():
    result = subprocess.run(
        [sys.executable, "check.py"],
        capture_output=True, text=True, check=False)
    token = result.stdout.strip()
    rc_by_token = {
        "HEALTHY": 0,
        "NO_STATE_FILE": 0,
        "AUTOSTART_RECOVERY_REQUIRED": 10,
        "RECOVERY_NEEDED_MANUAL": 11,
        "STATE_CORRUPT": 1,
    }
    assert token in rc_by_token or token.startswith("CHECK_FAILED"), \
        f"unexpected status token: {token!r} (stderr: {result.stderr})"
    if token in rc_by_token:
        assert result.returncode == rc_by_token[token], \
            f"token {token} with rc={result.returncode}"


CASES = [
    ("no-state-file", case_no_state_file),
    ("recovery-required", case_recovery_required),
    ("recovery-manual", case_recovery_manual),
    ("healthy", case_healthy),
    ("corrupt-state", case_corrupt_state),
    ("cli-contract", case_cli_contract),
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
