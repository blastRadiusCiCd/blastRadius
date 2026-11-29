#!/usr/bin/env python3
"""
DOOR-RESTORE - phone-side door recovery tool.
Pure stdlib. Idempotent. Exits 0 only on HEALTHY after verify.
Logs all phases with ISO timestamps.
"""

import subprocess
import sys
import time
import os
from datetime import datetime
from pathlib import Path
from typing import Tuple

# The heartbeat location and threshold are operator-configured; the defaults
# are placeholders pending deployment evidence, not evidenced values.
CONFIG = {
    "heartbeat_path": os.getenv("DOOR_RESTORE_HEARTBEAT_PATH", "~/.cache/ymfm/heartbeat"),
    "heartbeat_max_age_s": int(os.getenv("DOOR_RESTORE_HEARTBEAT_MAX_AGE_S", "45")),
}

TS_IP = "100.119.19.48"
SSH_PORT = 2222
OLLAMA_PORT = 11434
LOG_PATH = Path.home() / "fleet/ymfm/logs/door-restore.log"


def log(msg: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().isoformat()
    with LOG_PATH.open("a") as f:
        f.write(f"{ts} {msg}\n")
    # also emit to stderr when human action is required
    if "HUMAN" in msg:
        print(msg, file=sys.stderr)


def run_cmd(args: list[str], timeout: int = 8, capture: bool = True) -> Tuple[bool, str]:
    try:
        r = subprocess.run(
            args,
            capture_output=capture,
            text=True,
            timeout=timeout,
            check=False,
        )
        return (r.returncode == 0, r.stdout.strip() if capture else "")
    except subprocess.TimeoutExpired:
        return (False, "timeout")
    except FileNotFoundError:
        return (False, "command not found")
    except Exception as e:  # pylint: disable=broad-except
        return (False, str(e))


def ping_reachable() -> bool:
    # cheapest possible test
    ok, _ = run_cmd(["ping", "-c", "1", "-W", "2", TS_IP])
    return ok


def ssh_probe() -> bool:
    # uses the existing key-only door script style
    cmd = [
        "ssh", "-o", "ConnectTimeout=4", "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new", "-p", str(SSH_PORT),
        TS_IP, "echo door-probe-ok"
    ]
    ok, out = run_cmd(cmd, timeout=6)
    return ok and "door-probe-ok" in out


def run_through_door(remote_cmd: str) -> Tuple[bool, str]:
    ssh_cmd = [
        "ssh", "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new", "-p", str(SSH_PORT),
        TS_IP, remote_cmd
    ]
    return run_cmd(ssh_cmd, timeout=12)


def get_service_states() -> dict:
    ok, out = run_through_door(
        "for s in ssh docker ollama; do echo $s=$(systemctl is-active $s 2>/dev/null || echo unknown); done"
    )
    if not ok:
        return {"ssh": "unknown", "docker": "unknown", "ollama": "unknown"}
    states = {}
    for token in out.strip().split():
        if "=" in token:
            k, v = token.split("=", 1)
            states[k] = v
    return {
        "ssh": states.get("ssh", "unknown"),
        "docker": states.get("docker", "unknown"),
        "ollama": states.get("ollama", "unknown"),
    }


def is_heartbeat_fresh() -> bool:
    path = CONFIG["heartbeat_path"]
    threshold = CONFIG["heartbeat_max_age_s"]
    log(f"NOTE: using configured heartbeat_path={path} heartbeat_max_age_s={threshold}")
    cmd = f"test -f {path} && echo $(( $(date +%s) - $(stat -c %Y {path} 2>/dev/null || echo 9999) )) || echo 9999"
    ok, out = run_through_door(cmd)
    if not ok:
        return False
    try:
        age = int(out.strip())
        return age < threshold
    except ValueError:
        return False


def classify() -> str:
    log("PROBE started")

    if not ping_reachable():
        log("PROBE -> TAILNET-DOWN (no ICMP reply)")
        return "TAILNET-DOWN"

    if not ssh_probe():
        log("PROBE -> WSL-DOWN (ping ok, SSH forward dead after self-heal window)")
        return "WSL-DOWN"

    services = get_service_states()
    log(f"PROBE services: {services}")
    if any(v != "active" for v in services.values()):
        log("PROBE -> SERVICES-DOWN (one or more systemd units inactive)")
        return "SERVICES-DOWN"

    # Ollama app check - Windows-side Ollama must be serving even if systemd thinks it's up
    ok, _ = run_through_door(f"curl --max-time 3 -s http://127.0.0.1:{OLLAMA_PORT}/api/tags >/dev/null && echo ok || (echo fail; exit 1)")
    if not ok:
        log("PROBE -> OLLAMA-APP-DOWN (HTTP endpoint unresponsive)")
        return "OLLAMA-APP-DOWN"

    if not is_heartbeat_fresh():
        log("PROBE -> SERVICES-DOWN (heartbeat stale)")
        return "SERVICES-DOWN"

    log("PROBE -> HEALTHY")
    return "HEALTHY"


def human_ubuntu_launch() -> None:
    instruction = "HUMAN STEP: Launch the Ubuntu-24.04 app AS ADMINISTRATOR on the home laptop and leave the window open."
    log(instruction)
    print(instruction, file=sys.stderr)


def act(recovery_class: str) -> None:
    if recovery_class == "TAILNET-DOWN":
        log("ACT: no automation possible for tailnet-down")
        return

    if recovery_class == "WSL-DOWN":
        human_ubuntu_launch()
        log("ACT: waiting 28s for WSL + self-heal then re-probe")
        time.sleep(28)
        return

    if recovery_class == "SERVICES-DOWN":
        log("ACT: restarting services through door")
        run_through_door(
            "sudo systemctl start ssh docker ollama 2>/dev/null; "
            "sudo systemctl is-active ssh docker ollama"
        )
        time.sleep(3)
        return

    if recovery_class == "OLLAMA-APP-DOWN":
        log("ACT: attempting Ollama restart sequence through door")
        run_through_door(
            "sudo systemctl restart ollama 2>/dev/null; "
            "pkill -f 'ollama app' 2>/dev/null || true; "
            "nohup /mnt/c/Users/*/AppData/Local/Programs/Ollama/ollama.exe start >/dev/null 2>&1 &"
        )
        time.sleep(8)
        return


def verify() -> bool:
    log("VERIFY started")
    if not ssh_probe():
        log("VERIFY failed: SSH still dead")
        return False

    services = get_service_states()
    if any(v != "active" for v in services.values()):
        log(f"VERIFY failed: services not all active: {services}")
        return False

    # Ollama HTTP check to match classify() HEALTHY criteria
    ok, _ = run_through_door(f"curl --max-time 3 -s http://127.0.0.1:{OLLAMA_PORT}/api/tags >/dev/null && echo ok || (echo fail; exit 1)")
    if not ok:
        log("VERIFY failed: Ollama HTTP endpoint unresponsive")
        return False

    if not is_heartbeat_fresh():
        log("VERIFY failed: heartbeat stale")
        return False

    log("VERIFY passed - door fully healthy")
    return True


def main() -> int:
    log("=== DOOR-RESTORE run started ===")

    for attempt in range(3):  # idempotent retry loop for human-step case
        cls = classify()

        if cls == "HEALTHY":
            log("Final state: HEALTHY")
            return 0

        act(cls)

        # after action, always re-verify
        if verify():
            log("Recovery claim proven")
            return 0

        if cls == "WSL-DOWN" and attempt == 0:
            log("Re-probing after human Ubuntu launch instruction")
            time.sleep(12)  # extra buffer
            continue

        if cls == "TAILNET-DOWN":
            log("Giving up - tailnet unreachable")
            break

    log("Recovery failed or partial")
    return 1


if __name__ == "__main__":
    sys.exit(main())
