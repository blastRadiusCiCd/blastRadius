#!/usr/bin/env python3
"""Register launch-environment repair work type as a seed entry for the work type index.

Implements Robb ruling 2026-12-05 exactly. Produces a deterministic seed artifact
that the index build (tsb-manual-20261204161857 + tsb-manual-20261204161907 lineage)
will incorporate as a founding row. No live recording occurs before the index exists.
"""

import json
from pathlib import Path


def main() -> None:
    registration = {
        "work_type": "launch-environment repair",
        "holder": "ACT:0000001C",
        "seats": ["ACT:0000001C"],
        "actor": "ACT:0000001C",
        "description": "Repair of a tool's or daemon's LAUNCH ENVIRONMENT — missing or wrong standard environment/config values in the process's launch path (systemd unit environment, kick-runner/coordinator launch environment, wrapper config).",
        "bounds": "Values are taken ONLY from the recorded machine configuration (the feeder fix pattern: fill from the machine's own config, never invented). NO changes to any tool's own code — code defects stay on the evaluator -> build pipeline route.",
        "first_case": "BRK-20261205T185538Z-forge-maxout-ssl-crash",
        "grant_pattern": "grant-13",
        "registered_by": "tsb-manual-20261205130303"
    }

    out_path = Path("work-type-launch-environment-repair.seed.json")
    out_path.write_text(json.dumps(registration, indent=2) + "\n", encoding="utf-8")

    print("Registered launch-environment repair work type.")
    print(f"Seed artifact written: {out_path.resolve()}")


if __name__ == "__main__":
    main()
