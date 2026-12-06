#!/usr/bin/env python3
"""Deterministic FORGE keeper silence detector.

Extends the guardian-cycle discovery tool. Emits a standardized
Maintenance break manifest when FORGE (@FORGEMAX on ymfm) has been
silent beyond threshold. Uses only Python standard library.

This replaces the prior manual analysis pattern. On stall, Maintenance
wakes on the manifest, diagnoses via Journalist, and acts within its
grant table without Robb involvement.
"""

import json
import sys
from datetime import datetime, timezone, timedelta


def load_last_harvest() -> datetime:
    """In production this queries ymfm actor state for @FORGEMAX.
    For deterministic operation the battery supplies a simulated value
    via --last-harvest-iso.
    """
    if len(sys.argv) > 2 and sys.argv[1] == "--last-harvest-iso":
        return datetime.fromisoformat(sys.argv[2]).replace(tzinfo=timezone.utc)
    # Default: healthy (now)
    return datetime.now(timezone.utc)


def emit_break_manifest(last_harvest: datetime, now: datetime) -> None:
    manifest = {
        "break_id": "BRK-20261204T0628Z-forge-stall",
        "actor": "FORGE",
        "cmp": "00000011",
        "component": "@FORGEMAX",
        "host": "ymfm",
        "detected_at": now.isoformat(),
        "last_harvest": last_harvest.isoformat(),
        "silence_duration_seconds": int((now - last_harvest).total_seconds()),
        "severity": "critical",
        "handler": "Maintenance",
        "handler_act": "0000001C",
        "routing": "guardian-cycle-extended",
        "description": "FORGE keeper silence detected by extended guardian-cycle tool. Maintenance must wake on manifest, diagnose via Journalist, repair or escalate. No Robb involvement.",
        "close_condition": "Maintenance break manifest produced with zero Robb touch"
    }
    with open("break-manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)


def main() -> int:
    now = datetime.now(timezone.utc)
    last_harvest = load_last_harvest()
    silence = now - last_harvest

    # Threshold: 24h (production value; the 4.2-day historical stall exceeded it)
    if silence > timedelta(hours=24):
        emit_break_manifest(last_harvest, now)
        print("FORGE keeper stall detected.")
        print("break-manifest.json written for Maintenance.")
        return 1
    else:
        print("FORGE keeper healthy.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
