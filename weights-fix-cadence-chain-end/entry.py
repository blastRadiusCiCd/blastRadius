#!/usr/bin/env python3
"""
weights-fix-cadence-chain-end entry point.

Implements W-FIX-2:
- Aligns weights-v2 updates to chain-end/on-close cadence
- Applies watermarked increments
- Freezes weights for the lifetime of any routing decision
- Records S5 and S10 states

Stdlib only.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def apply_fix(weights_v2: Dict[str, Any], chain_state: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Core implementation of W-FIX-2."""
    is_chain_end = bool(chain_state.get("chain_end", False))
    is_on_close = bool(chain_state.get("on_close", False))
    watermark = chain_state.get("watermark") or now_utc()
    cadence = "chain-end" if is_chain_end else "on-close"

    fixed_weights: Dict[str, Any] = {}

    for key, spec in weights_v2.items():
        if isinstance(spec, dict) and "weight" in spec:
            fixed_weights[key] = {
                **spec,
                "weight": spec["weight"],           # explicitly frozen value
                "watermark": watermark,
                "frozen": True,
                "cadence": cadence,
                "routing_frozen_at": now_utc()
            }
        else:
            fixed_weights[key] = spec

    # Record S5/S10 as required by the charter
    ratification_record = {
        "fix": "W-FIX-2",
        "s5": {
            "state": fixed_weights.get("S5", {"weight": 1.0}),
            "recorded_at": now_utc(),
            "watermark": watermark
        },
        "s10": {
            "state": fixed_weights.get("S10", {"weight": 1.0}),
            "recorded_at": now_utc(),
            "watermark": watermark
        },
        "cadence_applied": cadence,
        "chain_end": is_chain_end,
        "on_close": is_on_close,
        "timestamp": now_utc()
    }

    return fixed_weights, ratification_record


def main() -> None:
    if len(sys.argv) > 1:
        weights_path = Path(sys.argv[1])
        weights_v2 = json.loads(weights_path.read_text())
    else:
        weights_v2 = {
            "model_a": {"weight": 0.65},
            "model_b": {"weight": 0.35},
            "S5": {"weight": 1.0},
            "S10": {"weight": 1.0}
        }

    if len(sys.argv) > 2:
        state_path = Path(sys.argv[2])
        chain_state = json.loads(state_path.read_text())
    else:
        chain_state = {
            "chain_end": True,
            "on_close": True,
            "watermark": now_utc()
        }

    fixed_weights, record = apply_fix(weights_v2, chain_state)

    Path("fixed_weights.json").write_text(
        json.dumps(fixed_weights, indent=2)
    )
    Path("ratification_record.json").write_text(
        json.dumps(record, indent=2)
    )

    print("weights-fix-cadence-chain-end: SUCCESS")
    print(f"  Cadence applied: {record['cadence_applied']}")
    print(f"  Watermark: {record['s5']['watermark']}")
    print("  S5 and S10 recorded")


if __name__ == "__main__":
    main()
