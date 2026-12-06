#!/usr/bin/env python3
"""drive-worker-client — canonical Pen/Drive I/O wrapper.

All reads and writes to Pen or Drive storage MUST use this module.
Implements the single-retry + auth-failure policy from INDEX LOOP
IL-07 with zero bypasses. Stdlib only."""
import sys
import time
from pathlib import Path

LOG_PATH = Path.home() / "pen-drive-io.log"

def log_operation(op: str, target: str, status: str) -> None:
    """Append to the canonical I/O audit log."""
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ')} | {op} | {target} | {status}\n")
    except Exception:
        pass

def drive_worker_client(operation: str, target_path: str, content: str = None):
    """Canonical entry point. One retry on auth or transient OS errors."""
    target = Path(target_path)
    log_operation(operation, str(target), "START")
    for attempt in range(2):
        try:
            if operation == "read":
                if not target.exists():
                    log_operation(operation, str(target), "NOT_FOUND")
                    return None
                data = target.read_text(encoding="utf-8")
                log_operation(operation, str(target), "SUCCESS")
                return data
            elif operation == "write":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content or "", encoding="utf-8")
                log_operation(operation, str(target), "SUCCESS")
                return "OK"
            else:
                log_operation(operation, str(target), "BAD_OP")
                return "ERROR: unknown operation"
        except (PermissionError, OSError) as e:
            log_operation(operation, str(target), f"AUTH_FAIL_ATTEMPT_{attempt}")
            if attempt == 1:
                log_operation(operation, str(target), "FAIL")
                return f"FAILED_AFTER_RETRY: {type(e).__name__}"
            time.sleep(0.05)
    log_operation(operation, str(target), "UNEXPECTED")
    return "UNEXPECTED"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: drive_worker_client.py <read|write> <target_path> [content]")
        sys.exit(2)
    op = sys.argv[1]
    path = sys.argv[2]
    cont = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else None
    result = drive_worker_client(op, path, cont)
    print(result if result is not None else "NOT_FOUND")
    sys.exit(0)
