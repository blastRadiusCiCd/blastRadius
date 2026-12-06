#!/usr/bin/env python3
"""Entry point for maintenance-fix-5-dispatch-unification.

Constructs demo manifests covering every dispatch path (including class-advisory
proof for missing_trigger and the planted unimplemented case), drives each
through Episode.run(), and records the complete actor log plus final result
for each case. The log is written to the workspace root (resolved via __file__
ascent)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from maintenance_actor import Episode


def build_manifest(cls, sub_cause):
    base = {
        "cls": cls,
        "sub_cause": sub_cause,
        "capability": None,
        "trigger": None,
        "repair_code": "GRT-013" if sub_cause == "missing_trigger" else "GRT-015",
        "kind": "wire" if sub_cause == "missing_trigger" else "operational",
        "source": "manifest"
    }
    if sub_cause == "launch_env_repair":
        base["repair_code"] = "GRT-014"
    return base


def main():
    cases = [
        ("missing_trigger_missing_capability", "MISSING_CAPABILITY", "missing_trigger"),
        ("missing_trigger_operational", "OPERATIONAL", "missing_trigger"),
        ("bootcamp_rejection", "MISSING_CAPABILITY", "bootcamp_rejection"),
        ("launch_env_repair", "MISSING_CAPABILITY", "launch_env_repair"),
        ("restart_daemon", "OPERATIONAL", "restart_daemon"),
        ("planted_unimplemented", "UNKNOWN", "planted_unimplemented"),
    ]

    output_lines = ["maintenance-fix-5 dispatch unification test run\n"]

    for name, cls_val, sub_cause in cases:
        manifest = build_manifest(cls_val, sub_cause)
        output_lines.append(f"\n=== {name} (cls={cls_val}, sub_cause={sub_cause}) ===")
        episode = Episode(manifest)
        result = episode.run()
        output_lines.append(episode.get_log())
        output_lines.append(f"Final result: {result}\n")

    workspace = Path(__file__).resolve().parents[2]
    log_path = workspace / "maintenance-fix-5.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    new_block = "\n".join(output_lines)
    if log_path.exists():
        with log_path.open("a") as f:
            f.write("\n\n" + new_block)
    else:
        log_path.write_text(new_block)

    print("Tool invoked successfully.")
    print(log_path.read_text())


if __name__ == "__main__":
    main()
