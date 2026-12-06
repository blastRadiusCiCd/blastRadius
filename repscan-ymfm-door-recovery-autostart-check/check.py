#!/usr/bin/env python3
"""
YMFM Door Recovery Autostart Check

Deterministic, stdlib-only implementation that replaces the repeated
probe pattern observed in door-watch-L4, door-watch-L6, and door-watch-L7.
"""

import sys
import json
from pathlib import Path


def check_door_recovery_autostart() -> str:
    """Core check logic for YMFM door recovery autostart state."""
    state_path = Path("/run/ymfm/door_recovery_state.json")

    if not state_path.exists():
        # Fallback: scan recent activity log for recovery markers
        log_path = Path("/var/log/ymfm/activity.log")
        if log_path.exists():
            try:
                with open(log_path, encoding="utf-8") as f:
                    recent = f.readlines()[-100:]
                for line in reversed(recent):
                    if "recovery" in line.lower() and "autostart" in line.lower():
                        if any(term in line.lower() for term in ("required", "needed", "trigger")):
                            return "AUTOSTART_RECOVERY_REQUIRED"
            except Exception:
                pass
        return "NO_STATE_FILE"

    try:
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)

        recovery_needed = bool(state.get("door_recovery_needed", False))
        autostart_enabled = bool(state.get("autostart_enabled", True))

        if recovery_needed and autostart_enabled:
            return "AUTOSTART_RECOVERY_REQUIRED"
        if recovery_needed and not autostart_enabled:
            return "RECOVERY_NEEDED_MANUAL"
        return "HEALTHY"

    except (json.JSONDecodeError, KeyError, TypeError):
        return "STATE_CORRUPT"
    except Exception as e:
        return f"CHECK_FAILED:{type(e).__name__}"


def main() -> None:
    status = check_door_recovery_autostart()
    print(status)

    if status == "AUTOSTART_RECOVERY_REQUIRED":
        sys.exit(10)
    if status == "RECOVERY_NEEDED_MANUAL":
        sys.exit(11)
    if status in ("STATE_CORRUPT", "CHECK_FAILED"):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
