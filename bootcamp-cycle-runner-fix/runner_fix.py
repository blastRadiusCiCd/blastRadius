import json
import os
import subprocess
import sys
from pathlib import Path

def _find_root(start_from=None):
    if start_from is None:
        p = Path(__file__).resolve().parent
    else:
        p = Path(start_from).resolve()
    while p != p.parent:
        if (p / "REGISTRY.json").exists() and (p / "born-terminable" / "bt.py").exists():
            return p
        p = p.parent
    return None

def _get_cycle_tmp_base():
    root = _find_root()
    if root is None:
        return Path(__file__).parent / ".cycle-tmp"
    return root / "bootcamp" / ".cycle-tmp"

CYCLE_TMP_BASE = _get_cycle_tmp_base()

def run_cycle(work, meta, name, bt_engine=None, timeout_s=600):
    root = _find_root()
    if bt_engine is None:
        if root is None:
            report = {
                "ok": False,
                "class": "s",
                "problems": ["root resolution failed: cannot locate default bt_engine"]
            }
            return False, report
        bt_engine = str(root / "born-terminable" / "bt.py")
    else:
        bt_engine = str(bt_engine)
    tmp_base = CYCLE_TMP_BASE
    tmp_base.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["TMPDIR"] = str(tmp_base)
    try:
        r = subprocess.run(
            [sys.executable, bt_engine, "cycle", str(work), "--name", name],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=env
        )
        stdout = r.stdout.strip()
        if stdout:
            try:
                report = json.loads(stdout)
                meta_p = Path(meta)
                meta_p.mkdir(parents=True, exist_ok=True)
                (meta_p / "cycle-report.json").write_text(
                    json.dumps(report, indent=1)
                )
                return bool(report.get("ok", False)), report
            except (json.JSONDecodeError, TypeError, KeyError):
                pass
        rc = getattr(r, 'returncode', -1)
        stderr_tail = (getattr(r, 'stderr', '') or '')[-500:]
        stdout_head = (getattr(r, 'stdout', '') or '')[:200]
        msg = f"cycle runner failed: rc={rc} stderr_tail={stderr_tail} stdout_head={stdout_head}"
        report = {"ok": False, "class": "s", "problems": [msg]}
        return False, report
    except subprocess.TimeoutExpired as exc:
        stderr = getattr(exc, 'stderr', '') or ''
        stderr_tail = stderr[-500:] if stderr else ''
        msg = f"cycle runner timed out after {timeout_s}s: stderr_tail={stderr_tail}"
        report = {"ok": False, "class": "s", "problems": [msg]}
        return False, report
    except Exception as exc:
        report = {"ok": False, "class": "s", "problems": [f"cycle runner failed: {type(exc).__name__}: {exc}"]}
        return False, report
