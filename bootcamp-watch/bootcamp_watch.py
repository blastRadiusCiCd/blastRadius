
#!/usr/bin/env python3
"""
bootcamp-watch — deterministic watcher for boot camp rejections.

Scans the toolshop backlog for jobs that have been rejected by the boot camp gate
and have not yet produced a corresponding break ticket. When found, it emits
a standardized break that the existing break-filer will deliver to Maintenance.

Only stdlib is used. All heavy lifting is performed by calling the canonical
toolshop CLI tools via subprocess.
"""

import sys
import json
import subprocess
import shutil
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _find_toolshop_ancestor(marker: str) -> Path | None:
    """Walk up from __file__ until a directory containing the marker is found.
    Enables correct operation inside an isolated copy tree placed under a
    toolshop-shaped ancestor (the bcwatchr2 isolated-tree proof).
    """
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / marker).exists():
            if any(p == ".bt-tmp" or p.startswith("bt-cycle-") for p in current.parts):
                current = current.parent
                continue
            return current
        current = current.parent
    return None


def get_real_home() -> str:
    """Derive real HOME via ancestor search. This is the HOME under which
    the production break_filer can successfully locate its supporting files.
    """
    root = _find_toolshop_ancestor("bin/toolshop")
    if root is None:
        root = _find_toolshop_ancestor("born-terminable/bt.py")
    if root is not None:
        return str(root.parent.parent.resolve())
    print("bootcamp-watch: error: unable to derive real HOME via ancestor search",
          file=sys.stderr)
    sys.exit(1)


def get_toolshop_cli() -> list[str]:
    """Resolve to full path via ancestor search; never bare 'toolshop'."""
    root = _find_toolshop_ancestor("bin/toolshop")
    if root is not None:
        cli_path = root / "bin" / "toolshop"
        if cli_path.is_file():
            return [sys.executable, str(cli_path)]
    which = shutil.which("toolshop")
    if which:
        return [which]
    print("bootcamp-watch: error: toolshop CLI not found via ancestor search or PATH",
          file=sys.stderr)
    sys.exit(1)


def run_cli(args: list[str]) -> dict:
    """Run a toolshop CLI command and return parsed JSON."""
    base = get_toolshop_cli()
    full_cmd = base + args
    env = dict(os.environ)
    env["HOME"] = get_real_home()
    result = subprocess.run(
        full_cmd,
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        print("bootcamp-watch: error: command did not return JSON", file=sys.stderr)
        print(result.stdout, file=sys.stderr)
        sys.exit(1)


def main() -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()

    query = {
        "kind": "gate-rejection",
        "gate": "bootcamp",
        "state": "parked",
        "since": cutoff,
        "has_break": False,
    }

    try:
        rejections = run_cli(["backlog", "query", "--json", json.dumps(query)])
    except subprocess.CalledProcessError as e:
        print(f"bootcamp-watch: failed to query backlog: {e}", file=sys.stderr)
        return 1

    if not rejections:
        print("bootcamp-watch: no unhandled boot camp rejections found")
        return 0

    print(f"bootcamp-watch: found {len(rejections)} unhandled boot camp rejection(s)")

    for rejection in rejections:
        break_payload = {
            "kind": "break",
            "subject": "boot camp rejection",
            "body": f"Boot camp gate rejected job {rejection['id']}.\n"
                    f"Original rejection: {json.dumps(rejection, indent=2)}\n"
                    f"Filed automatically by bootcamp-watch.",
            "source_tool": "bootcamp-watch",
            "source_fingerprint": rejection.get("fingerprint") or "None",
            "target_team": "Maintenance",
            "severity": "medium",
            "original_job_id": rejection["id"],
        }

        try:
            run_cli(["break-filer", "file", "--json", json.dumps(break_payload)])
            print(f"bootcamp-watch: filed break for job {rejection['id']}")
        except subprocess.CalledProcessError as e:
            print(f"bootcamp-watch: failed to file break for {rejection['id']}: {e}",
                  file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
