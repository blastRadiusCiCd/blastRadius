#!/usr/bin/env python3
"""Relay Charter Intake.

Consumes a Relay filing (relay-handoff.json + charter markdown) where the request names kind=charter. Extracts referral_id and tool_name from the charter header, builds a record carrying the complete charter text as build_case, invokes the backlog enqueue endpoint, and writes the resulting job_id as a confirmation record. This makes every charter filing visibly completed.

The executor never invents fields; all data is taken from the handoff and parsed charter. Stdlib only. Every subprocess uses python3.
"""
import json
import subprocess
import sys
import os
from datetime import datetime
from pathlib import Path


def parse_charter_header(charter_text: str):
    tool_name = "unknown"
    referral_id = "unknown"
    for line in charter_text.splitlines()[:40]:
        stripped = line.strip()
        if stripped.startswith("# Tool build charter —"):
            try:
                tool_name = stripped.split("—", 1)[1].strip()
            except IndexError:
                pass
        elif stripped.startswith("Backlog job:"):
            try:
                referral_id = stripped.split("Backlog job:", 1)[1].strip().split()[0]
            except IndexError:
                pass
        elif stripped.startswith("Referral:"):
            try:
                referral_id = stripped.split("Referral:", 1)[1].strip()
            except IndexError:
                pass
    return tool_name, referral_id


def main(argv):
    if len(argv) < 2:
        print("ERROR: relay_charter_intake.py <path-to-relay-handoff.json>")
        return 1

    handoff_path = Path(argv[1])
    if not handoff_path.is_file():
        print(f"ERROR: handoff file not found: {handoff_path}")
        return 1

    try:
        handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot parse handoff: {e}")
        return 1

    # Locate charter file (named in request or first .md)
    charter_path = None
    request = handoff.get("request") or {}
    if isinstance(request, dict) and isinstance(request.get("charter"), str):
        charter_path = handoff_path.parent / request["charter"]
    else:
        for name in handoff.get("files", {}):
            if name.endswith(".md") or "charter" in name.lower():
                charter_path = handoff_path.parent / name
                break

    if not charter_path or not charter_path.is_file():
        print("ERROR: charter markdown not found in filing")
        return 1

    charter_text = charter_path.read_text(encoding="utf-8")
    tool_name, referral_id = parse_charter_header(charter_text)

    # Hermetic paths for boot-camp staging while preserving exact production
    # default behaviour and the confirmation location declared in presence.json.
    script_dir = Path(__file__).parent
    backlog_script = Path(
        os.environ.get(
            "TB_BACKLOG_SCRIPT",
            str(Path.home() / "workspace" / "toolshop" / "toolshop-backlog" / "toolshop_backlog.py")
        )
    )

    record = {
        "source": "relay-charter-intake",
        "referral_id": referral_id,
        "tool_name": tool_name,
        "build_case": charter_text,
        "summary": f"Charter intake for {tool_name}",
        "kind": "charter"
    }

    try:
        env = dict(os.environ)
        proc = subprocess.run(
            [sys.executable, str(backlog_script), "enqueue"],
            input=json.dumps(record),
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
            env=env,          # respects TB_BACKLOG / TB_NO_SEND sandboxing
        )
        enqueue_out = json.loads(proc.stdout.strip())
        job_id = enqueue_out.get("job_id")
        if not job_id:
            print("ERROR: enqueue response contained no job_id")
            return 1
    except subprocess.CalledProcessError as e:
        print(f"ERROR: enqueue failed: {e.stderr.strip()}")
        return 1
    except Exception as e:
        print(f"ERROR: enqueue invocation failed: {e}")
        return 1

    confirmation = {
        "kind": "charter-intake-confirmation",
        "filing": handoff.get("filing_id", handoff_path.name),
        "job_id": job_id,
        "tool_name": tool_name,
        "status": "queued",
        "intake_ts": datetime.now().isoformat(),
        "confirmation_by": "relay-charter-intake"
    }

    conf_dir = script_dir / "state" / "confirmations"
    conf_dir.mkdir(parents=True, exist_ok=True)
    (conf_dir / f"{job_id}.json").write_text(
        json.dumps(confirmation, indent=2), encoding="utf-8"
    )

    # Mirror confirmation into Relay OUTPUT when present (same shape as existing record-append filings)
    output_dir = handoff_path.parent.parent / "OUTPUT"
    if output_dir.is_dir():
        (output_dir / f"confirmation-{job_id}.json").write_text(
            json.dumps(confirmation, indent=2), encoding="utf-8"
        )

    print(f"CONFIRMED {job_id} for charter {tool_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
