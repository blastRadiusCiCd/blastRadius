import subprocess
import json
import time
from datetime import datetime
from pathlib import Path
import sys
import shlex


def ntfy_topic() -> str:
    """Returns topic from kick-watch-ntfy.conf or '' on any error/missing file.
    Provides the error handling required by the design.
    """
    try:
        conf = Path.home() / "kick-watch-ntfy.conf"
        if conf.exists():
            content = conf.read_text(encoding="utf-8").strip()
            if content:
                return content.splitlines()[0].strip()
    except Exception:
        pass
    return ""


def list_drive_folder(folder_id: str) -> list:
    """MUST replace all calls to the banned hatch_gws_cli.
    Uses drive-worker-client.py (home-laptop, owner sign-in).
    JSON shape is UNKNOWN; parser tolerates array or dict wrapper,
    multiple timestamp keys, and skips unparseable items.
    """
    client = Path.home() / "workspace" / "agent-system-notes" / "drive-worker-client.py"
    if not client.exists():
        raise RuntimeError("DRIVE-FAIL: drive-worker-client.py not found")

    cmd = [sys.executable, str(client), "list", "--folder", folder_id]
    try:
        out = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("DRIVE-FAIL: list timeout") from e

    if out.returncode != 0:
        raise RuntimeError(f"DRIVE-FAIL: rc={out.returncode} stderr={out.stderr[:200]!r}")

    try:
        raw = out.stdout.strip() or "[]"
        data = json.loads(raw)
        if isinstance(data, dict):
            data = (data.get("files") or data.get("items") or
                    data.get("data") or [data])
        if not isinstance(data, list):
            data = []
    except Exception as e:
        raise RuntimeError(f"DRIVE-FAIL: JSON parse error: {e}") from e

    items = []
    time_keys = ("createdTime", "modifiedTime", "created_at", "updated_at")
    for f in data:
        if not isinstance(f, dict):
            continue
        name = f.get("name") or f.get("title")
        ts_str = None
        for key in time_keys:
            ts_str = f.get(key)
            if ts_str:
                break
        if not name or not ts_str:
            continue
        try:
            if isinstance(ts_str, str):
                ts_str = ts_str.replace("Z", "+00:00").replace("z", "+00:00")
                ts = datetime.fromisoformat(ts_str)
                items.append((name, ts))
        except Exception:
            continue
    return items


def send_ntfy(title: str, body: str) -> dict:
    """Returns structured result implementing A1/A15 ack discipline.
    Only status=='DELIVERED' clears the escalation.
    """
    topic = ntfy_topic()
    if not topic:
        return {
            "status": "RETRY",
            "failure_class": "NO-TOPIC",
            "detail": "NTFY_TOPIC missing from kick-watch-ntfy.conf"
        }

    curl_args = [
        "curl", "-s", "-m", "20",
        "-H", f"Title: {title}",
        "-H", "Priority: urgent",
        "-d", body,
        f"https://ntfy.sh/{topic}"
    ]
    remote = shlex.join(curl_args)

    for attempt in range(1, 4):
        try:
            out = subprocess.run(
                [str(YMFM_SSH), remote],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired:
            if attempt == 3:
                return {
                    "status": "RETRY",
                    "failure_class": "DOOR-DOWN",
                    "detail": "SSH timeout on all 3 attempts"
                }
            time.sleep(8)
            continue

        rc = out.returncode
        stderr = out.stderr or ""

        if rc == 255 or "Connection refused" in stderr or "Host unreachable" in stderr or "No route to host" in stderr:
            failure_class = "DOOR-DOWN"
            if attempt == 3:
                return {
                    "status": "RETRY",
                    "failure_class": failure_class,
                    "detail": f"rc={rc} stderr={stderr[:100]!r}"
                }
            time.sleep(8)
            continue

        if rc != 0:
            failure_class = "NTFY-REJECT"
            if attempt == 3:
                return {
                    "status": "RETRY",
                    "failure_class": failure_class,
                    "detail": f"rc={rc} stdout={out.stdout[:120]!r} stderr={stderr[:100]!r}"
                }
            time.sleep(8)
            continue

        if '"event":"message"' in out.stdout:
            return {
                "status": "DELIVERED",
                "failure_class": None,
                "detail": "ntfy accepted"
            }

        failure_class = "NTFY-REJECT"
        if attempt == 3:
            return {
                "status": "RETRY",
                "failure_class": failure_class,
                "detail": f"no event:message in {out.stdout[:120]!r}"
            }
        time.sleep(8)

    return {"status": "RETRY", "failure_class": "PARSE-FAIL", "detail": "exited retry loop"}