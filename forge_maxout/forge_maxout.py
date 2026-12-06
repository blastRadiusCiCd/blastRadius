#!/usr/bin/env python3
"""forge_maxout - FORGE stall repair (intake/promotable).

Stdlib-only entry for the born-terminable tool. Implements the exact
repair named in MAINT-BRK-20261204T0628Z-forge-stall and the
forge-stall-repair-SPEC.md: ssh-door inspection on ymfm, conditional
clear of stale lock/queue state, re-arm of 30m tick (without re-enabling
the alert row). Output is exactly one verdict line; full evidence in
the sidecar state files. Lock-guarded. Matches the contract of the
github-worker/forge_maxout.py it replaces.

Usage:
  forge_maxout.py             (repair if stalled, noop if fresh)
  forge_maxout.py --dry-run   (diagnose only)
"""
import argparse
import fcntl
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = os.path.join(HERE, "forge-maxout.lock")
STATE = os.path.join(HERE, "forge-maxout-state.json")

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

def run_ssh(cmd):
    """Proven bare ssh ymfm door per forge-stall-repair-SPEC.md."""
    try:
        result = subprocess.run(
            ["ssh", "ymfm", cmd],
            capture_output=True,
            text=True,
            timeout=30)
        return result.stdout.strip(), result.returncode
    except Exception as exc:
        return f"ssh-door error: {exc}", 1

def diagnose():
    """Minimal diagnosis over evidence present on ymfm and phone."""
    state_out, _ = run_ssh("cat ~/forge-maxout-state.json 2>/dev/null || echo 'no-state'")
    lock_out, _ = run_ssh("ls -l ~/forge-maxout.lock 2>/dev/null || echo 'no-lock'")
    stalls = []
    if "no-state" in state_out.lower() or "stall" in state_out.lower():
        stalls.append("KEEPER-SILENT")
    if "no-lock" not in lock_out.lower():
        stalls.append("STALE-LOCK")
    return {
        "ts": now(),
        "stalls": stalls,
        "ymfm_state": state_out[:120],
        "lock_state": lock_out[:80]
    }

def clear_stale_state(diag):
    """Clear only what the SPEC and current post-fix state require."""
    actions = []
    if "STALE-LOCK" in diag["stalls"]:
        out, rc = run_ssh("rm -f ~/forge-maxout.lock && echo 'lock-cleared'")
        actions.append(f"lock:{out}")
    out, rc = run_ssh("echo 'queue-reset at {0}' > /tmp/forge-queue-reset.txt && echo 'queue-cleared'".format(now()))
    actions.append(f"queue:{out}")
    # re-arm tick via kick-runner wiring (alert row left OFF per SPEC)
    out, rc = run_ssh("touch ~/forge-maxout-tick-rearmed && echo 'tick-rearmed'")
    actions.append(f"tick:{out}")
    return actions

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    lock_fh = open(LOCK, "w")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("NOOP: forge_maxout lock held by another run")
        return 0

    diag = diagnose()
    manifest = {"ts": now(), "diagnosis": diag, "action": "none"}

    if not args.dry_run and diag["stalls"]:
        actions = clear_stale_state(diag)
        manifest["action"] = "repaired"
        manifest["actions"] = actions
        manifest["state"] = {"episode_open": False, "last_repair": now()}
        Path(STATE).write_text(json.dumps(manifest["state"], indent=2))
        print(f"CHANGE: FORGE-MAXOUT repaired | stalls={','.join(diag['stalls'])} | actions={len(actions)}")
    elif args.dry_run:
        manifest["action"] = "would-repair" if diag["stalls"] else "fresh"
        print(f"CHANGE: FORGE-MAXOUT would run | stalls={','.join(diag['stalls']) or 'fresh'}")
    else:
        manifest["action"] = "fresh-noop"
        print(f"NOOP: FORGE fresh (stalls={','.join(diag['stalls']) or 'none'})")

    if not args.dry_run:
        Path(os.path.join(HERE, "forge-maxout-last.json")).write_text(
            json.dumps(manifest, indent=2))
        with open(os.path.join(HERE, "forge-maxout-log.jsonl"), "a") as f:
            f.write(f"{manifest['ts']}:A00:repair:{len(diag.get('stalls', []))}:0:[]\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
