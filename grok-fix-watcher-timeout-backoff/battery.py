#!/usr/bin/env python3
"""Battery for watcher timeout backoff fix. Drives main.py subprocess in hermetic sandboxes."""
import subprocess
import sys
import tempfile
import time
import json
import os
from pathlib import Path

def run_watcher(table_path, state_dir, dry_run=False):
    here = Path(__file__).parent.resolve()
    main_py = here / "main.py"
    args = [sys.executable, str(main_py), "run", "--table", str(table_path), "--state-dir", str(state_dir)]
    if dry_run:
        args.append("--dry-run")
    env = os.environ.copy()
    env["HOME"] = str(state_dir.parent)
    start = time.time()
    p = subprocess.run(args, capture_output=True, text=True, env=env, timeout=60)
    elapsed = time.time() - start
    log_path = state_dir / "trigger-watcher.log.jsonl"
    state_path = state_dir / "watcher-state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    log_lines = log_path.read_text().splitlines() if log_path.exists() else []
    return elapsed, p.stdout, p.stderr, log_lines, state, p.returncode

def has_event(log_lines, event, tool_name):
    for line in log_lines:
        try:
            rec = json.loads(line)
            if rec.get("event") == event and rec.get("tool_name") == tool_name:
                return True
        except Exception:
            pass
    return False

def main():
    passed_count = 0
    total_cases = 5
    # hung-tool sequence (cases 1-3)
    with tempfile.TemporaryDirectory() as tmp:
        sb = Path(tmp)
        state_dir = sb / "state"
        table_path = sb / "triggers.json"
        marker_path = sb / "hung.marker"
        trigger_file = sb / "trigger.file"
        trigger_file.touch()
        os.utime(str(trigger_file), (time.time() - 10000, time.time() - 10000))
        table = {
            "tools": {
                "hung-tool": {
                    "enabled": True,
                    "timeout_seconds": 2,
                    "backoff_seconds": 30,
                    "command": [
                        sys.executable, "-c",
                        f"import time; open('{marker_path}', 'a').write('hung executed\\n'); time.sleep(30)"
                    ],
                    "triggers": [{
                        "id": "age",
                        "type": "state_age",
                        "path": str(trigger_file),
                        "max_age_hours": 0.0001
                    }]
                }
            }
        }
        table_path.write_text(json.dumps(table))
        # CASE timeout-records-backoff
        elapsed1, stdout1, stderr1, log1, state1, rc1 = run_watcher(table_path, state_dir)
        entry1 = state1.get("timeouts", {}).get("hung-tool", {})
        diff1 = entry1.get("backoff_until_epoch", 0) - entry1.get("last_timeout_epoch", 0) if "last_timeout_epoch" in entry1 else 0
        case1_pass = (elapsed1 >= 1.5 and rc1 == 0 and has_event(log1, "tool_timeout", "hung-tool") and
                      "hung-tool" in state1.get("timeouts", {}) and abs(diff1 - 30) < 5 and
                      entry1.get("consecutive_timeouts") == 1 and entry1.get("timeout_seconds") == 2 and
                      len(marker_path.read_text().splitlines()) == 1 if marker_path.exists() else False)
        print("CASE timeout-records-backoff PASS must" if case1_pass else "CASE timeout-records-backoff FAIL must")
        if case1_pass: passed_count += 1
        # CASE second-pass-skips-in-backoff
        time.sleep(0.5)
        elapsed2, stdout2, stderr2, log2, state2, rc2 = run_watcher(table_path, state_dir)
        marker_lines2 = len(marker_path.read_text().splitlines()) if marker_path.exists() else 0
        entry2 = state2.get("timeouts", {}).get("hung-tool", {})
        case2_pass = (elapsed2 < 1.5 and rc2 == 0 and marker_lines2 == 1 and
                      has_event(log2, "skip_backoff", "hung-tool") and
                      entry2.get("backoff_until_epoch", 0) > time.time())
        print("CASE second-pass-skips-in-backoff PASS must" if case2_pass else "CASE second-pass-skips-in-backoff FAIL must")
        if case2_pass: passed_count += 1
        # CASE backoff-expiry-retries
        if "timeouts" in state2 and "hung-tool" in state2["timeouts"]:
            state2["timeouts"]["hung-tool"]["backoff_until_epoch"] = time.time() - 10
            state2["timeouts"]["hung-tool"]["backoff_until"] = "2020-01-01T00:00:00"
            (state_dir / "watcher-state.json").write_text(json.dumps(state2, indent=1, sort_keys=True))
        elapsed3, stdout3, stderr3, log3, state3, rc3 = run_watcher(table_path, state_dir)
        marker_lines3 = len(marker_path.read_text().splitlines()) if marker_path.exists() else 0
        entry3 = state3.get("timeouts", {}).get("hung-tool", {})
        case3_pass = (marker_lines3 == 2 and has_event(log3, "tool_timeout", "hung-tool") and
                      entry3.get("consecutive_timeouts") == 2 and
                      entry3.get("backoff_until_epoch", 0) > time.time())
        print("CASE backoff-expiry-retries PASS must" if case3_pass else "CASE backoff-expiry-retries FAIL must")
        if case3_pass: passed_count += 1
    # CASE success-clears-backoff
    with tempfile.TemporaryDirectory() as tmp:
        sb = Path(tmp)
        state_dir = sb / "state"
        table_path = sb / "triggers.json"
        trigger_file = sb / "trigger.file"
        trigger_file.touch()
        os.utime(str(trigger_file), (time.time() - 10000, time.time() - 10000))
        table = {
            "tools": {
                "healthy-tool": {
                    "enabled": True,
                    "timeout_seconds": 10,
                    "command": [sys.executable, "-c", "print('CHANGE: ok')"],
                    "triggers": [{
                        "id": "age",
                        "type": "state_age",
                        "path": str(trigger_file),
                        "max_age_hours": 0.0001
                    }]
                }
            }
        }
        table_path.write_text(json.dumps(table))
        state_dir.mkdir(parents=True, exist_ok=True)
        initial_state = {
            "baselines": {},
            "timeouts": {
                "healthy-tool": {
                    "last_timeout": "2020-01-01T00:00:00",
                    "last_timeout_epoch": time.time() - 100,
                    "backoff_until": "2020-01-01T00:00:00",
                    "backoff_until_epoch": time.time() - 50,
                    "consecutive_timeouts": 1,
                    "timeout_seconds": 10
                }
            }
        }
        (state_dir / "watcher-state.json").write_text(json.dumps(initial_state, indent=1, sort_keys=True))
        elapsed4, stdout4, stderr4, log4, state4, rc4 = run_watcher(table_path, state_dir)
        has_change4 = "CHANGE:" in stdout4
        no_entry4 = "healthy-tool" not in state4.get("timeouts", {})
        case4_pass = has_change4 and no_entry4 and rc4 == 0
        print("CASE success-clears-backoff PASS must" if case4_pass else "CASE success-clears-backoff FAIL must")
        if case4_pass: passed_count += 1
    # CASE no-backoff-no-regression
    with tempfile.TemporaryDirectory() as tmp:
        sb = Path(tmp)
        state_dir = sb / "state"
        table_path = sb / "triggers.json"
        trigger_file = sb / "trigger.file"
        trigger_file.touch()
        os.utime(str(trigger_file), (time.time() - 10000, time.time() - 10000))
        table = {
            "tools": {
                "healthy-tool": {
                    "enabled": True,
                    "timeout_seconds": 10,
                    "command": [sys.executable, "-c", "print('CHANGE: ok')"],
                    "triggers": [{
                        "id": "age",
                        "type": "state_age",
                        "path": str(trigger_file),
                        "max_age_hours": 0.0001
                    }]
                }
            }
        }
        table_path.write_text(json.dumps(table))
        elapsed5, stdout5, stderr5, log5, state5, rc5 = run_watcher(table_path, state_dir)
        has_change5 = "CHANGE:" in stdout5
        has_baselines5 = "healthy-tool" in state5.get("baselines", {})
        no_timeouts5 = "healthy-tool" not in state5.get("timeouts", {})
        case5_pass = has_change5 and has_baselines5 and no_timeouts5 and rc5 == 0
        print("CASE no-backoff-no-regression PASS must" if case5_pass else "CASE no-backoff-no-regression FAIL must")
        if case5_pass: passed_count += 1
    sys.exit(0 if passed_count == total_cases else 1)

if __name__ == "__main__":
    main()
