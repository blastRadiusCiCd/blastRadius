#!/usr/bin/env python3
"""Installs the corrected packet_evidence implementation into the backlog.

Resolves all paths by ascending from __file__ to the ancestor containing
both toolshop and agent-system-notes subdirectories. Backs up the target
before replacing it with the fixed payload. Stdlib only.
"""

import shutil
import sys
from pathlib import Path

def _workspace_root():
    here = Path(__file__).resolve().parent
    for p in [here, *here.parents]:
        if (p / "toolshop").is_dir() and (p / "agent-system-notes").is_dir():
            return p
    return here.parent.parent

def main():
    HERE = Path(__file__).resolve().parent
    ws = _workspace_root()
    target = ws / "toolshop" / "toolshop-backlog" / "packet_evidence.py"
    fixed = HERE / "fixed_packet_evidence.py"
    if not fixed.is_file():
        print("ERROR: fixed_packet_evidence.py payload missing from tool tree")
        sys.exit(1)
    backup_dir = ws / "toolshop" / "toolshop-backlog" / "versions"
    backup_dir.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        ts = int(target.stat().st_mtime)
        backup = backup_dir / f"packet_evidence.py.{ts}"
        shutil.copy2(target, backup)
        print(f"Backed up original to {backup}")
    shutil.copy2(fixed, target)
    print(f"Installed corrected implementation at {target}")
    print("evidence-guard-named-files-fix complete")
    return 0

if __name__ == "__main__":
    sys.exit(main())
