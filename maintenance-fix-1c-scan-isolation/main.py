#!/usr/bin/env python3
import argparse
import json
import shutil
import sys
from pathlib import Path

MAX_ATTEMPTS = 2

def find_root() -> Path:
    """Walk up from current file to locate the toolshop tree root using G-17 r13 pattern."""
    current = Path(__file__).resolve().parent
    while str(current) != str(current.parent):
        if (current / "REGISTRY.json").exists() or (current.name == "toolshop"):
            return current
        current = current.parent
    return Path(__file__).resolve().parent

def scan_inbox(inbox_dir: str | Path):
    """Per-file isolated scan pass with quarantine on repeat-wake threshold.
    Moves item to done/ on any terminal disposition. Continues pass after
    any single-item failure."""
    inbox = Path(inbox_dir)
    if not inbox.exists():
        return
    quarantine_dir = inbox / "quarantine"
    done_dir = inbox / "done"
    quarantine_dir.mkdir(exist_ok=True)
    done_dir.mkdir(exist_ok=True)
    items = sorted(p for p in inbox.iterdir() if p.is_file() and p.suffix == ".json")
    for item_path in items:
        if not item_path.exists():
            continue
        attempts = 0
        success = False
        while attempts < MAX_ATTEMPTS and not success:
            try:
                with open(item_path, encoding="utf-8") as f:
                    manifest = json.load(f)
                if manifest.get("poison", False):
                    raise RuntimeError("poison head")
                success = True
                shutil.move(str(item_path), str(done_dir / item_path.name))
            except Exception:
                attempts += 1
                if attempts >= MAX_ATTEMPTS:
                    shutil.move(str(item_path), str(quarantine_dir / item_path.name))
                    break

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Maintenance actor scan with isolation fix")
    parser.add_argument("--scan-inbox", metavar="DIR", help="Process manifests in the given inbox with isolation")
    args = parser.parse_args()
    if args.scan_inbox:
        scan_inbox(args.scan_inbox)
        sys.exit(0)
    else:
        parser.print_help()
        sys.exit(2)
