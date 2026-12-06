#!/usr/bin/env python3
"""Risk weight set parameter sheet (S6) per ratified W-FIX-4.

Pure-max clamp [0,5], prior 4.0, gates at 2.0/3.0/4.0, framing and
observability binary flags. This script is the single source of the
deterministic record.
"""
import json
from pathlib import Path


def get_risk_weight_set():
    return {
        "schema_version": "S6",
        "record": "weights-risk-set-parameter-sheet",
        "dimensions": 7,
        "scoring": {
            "method": "pure_max",
            "clamp": [0, 5],
            "prior": 4.0,
            "gates": [2.0, 3.0, 4.0]
        },
        "binary_flags": {
            "framing": True,
            "observability": True
        },
        "note": "Ratified parameter sheet for W-FIX-4. Deterministic output of this tool."
    }


def main():
    sheet = get_risk_weight_set()
    out_dir = Path.home() / "workspace" / "ladder"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "S6_risk_weights.json"
    out_path.write_text(json.dumps(sheet, indent=2), encoding="utf-8")
    print("WEIGHTS-RISK-SET-PARAMETER-SHEET: S6 recorded")
    print(json.dumps(sheet, indent=2))


if __name__ == "__main__":
    main()
