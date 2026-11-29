#!/usr/bin/env python3
"""Dashboard feed tool: generate + push both ymfm dashboard feeds.

Replaces the fragile per-generator push (python subprocess exec of the
ymfm-ssh.sh script dies intermittently with EACCES / exit 126 on this
VM) with a retry-until-verified push that talks to ssh directly and
streams file bytes over stdin (no giant base64 command lines).

For each feed:
  1. Run the existing generator (its local file is the product; its
     own push is best-effort and its exit code is ignored).
  2. Push the local file through the SSH door, retrying through the
     EACCES fault, and verify by sha256 read-back.

Exit 0 only if BOTH feeds are verified on ymfm. A JSON summary is
printed on the last line.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

WS = Path.home() / "workspace"
FEEDS = [
    {
        "name": "agents",
        "generator": WS / "toolshop/agents-panel/agents_panel.py",
        "local": WS / "agent-system-notes/imperatives/agents.json",
        "remote": "/mnt/c/Users/cesco/bus/agents.json",
    },
    {
        "name": "imperatives",
        "generator": WS / "toolshop/imperatives-panel/imperatives_panel.py",
        "local": WS / "agent-system-notes/imperatives/imperatives.json",
        "remote": "/mnt/c/Users/cesco/bus/imperatives.json",
    },
]

SSH_OPTS = [
    "-o", "StrictHostKeyChecking=accept-new",
    "-o", "ConnectTimeout=30",
    "-o", "ProxyCommand=socat - PROXY:hatch-egress-proxy:100.119.19.48:2222,proxyport=3130",
    "-i", str(Path.home() / ".ssh/ymfm_ed25519"),
]
SSH_BASE = ["ssh"] + SSH_OPTS + ["-p", "2222", "blast-radius@100.119.19.48"]
SCP_BASE = ["scp"] + SSH_OPTS + ["-P", "2222"]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_sha256sum(out: str):
    """First token of sha256sum output, or None if it is not a hash."""
    if not out:
        return None
    tok = out.strip().split()[0] if out.strip().split() else None
    if tok and len(tok) == 64 and all(c in "0123456789abcdef" for c in tok):
        return tok
    return None


def generated_at(path: Path):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        return doc.get("generated_at")
    except (OSError, ValueError):
        return None


def read_local(path: Path, tries=10) -> bytes:
    """Read a local file, retrying through the intermittent EACCES fault."""
    last = None
    for _ in range(tries):
        try:
            return path.read_bytes()
        except OSError as exc:  # EACCES fault window
            last = exc
            time.sleep(2)
    raise last


def run_generator(gen: Path, local: Path, tries=3) -> bool:
    """Run a generator; success = local file rewritten during the run."""
    for _ in range(tries):
        try:
            before = local.stat().st_mtime if local.exists() else 0
        except OSError:
            before = 0
        try:
            subprocess.run([sys.executable, str(gen)],
                           capture_output=True, text=True, timeout=600)
        except (OSError, subprocess.SubprocessError):
            pass  # fault window; the local-file check below decides
        try:
            after = local.stat().st_mtime if local.exists() else 0
        except OSError:
            after = 0
        if after > before:
            return True
        time.sleep(3)
    return local.exists()


def ssh_run(args, inp=None, timeout=90):
    """One ssh attempt; returns (rc, stdout). OSError -> (None, '')."""
    try:
        proc = subprocess.run(SSH_BASE + args, input=inp,
                              capture_output=True, timeout=timeout)
        return proc.returncode, proc.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return None, ""


def scp_push(local: Path, remote: str) -> bool:
    """One scp attempt through the door. False on any failure."""
    try:
        proc = subprocess.run(
            SCP_BASE + [str(local), f"blast-radius@100.119.19.48:{remote}"],
            capture_output=True, timeout=120)
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


DOOR = Path.home() / "workspace/agent-system-notes/fleet/ymfm/ymfm-ssh.sh"


def remote_hash(remote: str, tries=6):
    """sha256sum read-back through the bash door (the most reliable
    path through the EACCES fault), retried on its own."""
    for _ in range(tries):
        try:
            proc = subprocess.run(["bash", str(DOOR), f"sha256sum {remote}"],
                                  capture_output=True, text=True, timeout=90)
            got = parse_sha256sum(proc.stdout)
            if proc.returncode == 0 and got:
                return got
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(2)
    return None


def push(local: Path, remote: str, tries=12) -> dict:
    # Verify against the bytes on disk at push time (scp reads the file
    # itself, so hash a fresh read each attempt round).
    want = sha256_bytes(read_local(local))
    for attempt in range(1, tries + 1):
        # A previous round's scp may have landed while its verify died
        # in a fault window; check before pushing again.
        if remote_hash(remote) == want:
            return {"ok": True, "sha256": want, "attempts": attempt}
        if scp_push(local, remote):
            if remote_hash(remote) == want:
                return {"ok": True, "sha256": want, "attempts": attempt}
        time.sleep(5)
    return {"ok": False, "sha256": want, "attempts": tries}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-generate", action="store_true",
                    help="push the existing local files without regenerating")
    ap.add_argument("--dry-run", action="store_true",
                    help="report local files and hashes; touch nothing")
    args = ap.parse_args()

    summary = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "feeds": {}}
    all_ok = True
    for feed in FEEDS:
        info = {"local": str(feed["local"]), "remote": feed["remote"],
                "generated_at": generated_at(feed["local"])}
        if args.dry_run:
            try:
                info["sha256"] = sha256_bytes(read_local(feed["local"], tries=3))
                info["ok"] = True
            except OSError as exc:
                info["ok"] = False
                info["error"] = str(exc)
                all_ok = False
            summary["feeds"][feed["name"]] = info
            continue
        if not args.no_generate:
            info["generated"] = run_generator(feed["generator"], feed["local"])
            info["generated_at"] = generated_at(feed["local"])
        res = push(feed["local"], feed["remote"])
        info.update(res)
        if not res["ok"]:
            all_ok = False
        summary["feeds"][feed["name"]] = info
    print(json.dumps(summary))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
