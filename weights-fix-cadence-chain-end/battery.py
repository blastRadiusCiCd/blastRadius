#!/usr/bin/env python3
"""
Battery test for weights-fix-cadence-chain-end.

Exercises the real production behaviour of the W-FIX-2 implementation.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def test_real_behaviour() -> None:
    test_weights = {
        "model_a": {"weight": 0.72},
        "model_b": {"weight": 0.28},
        "S5": {"weight": 1.0, "note": "primary"},
        "S10": {"weight": 1.0, "note": "secondary"}
    }

    test_state = {
        "chain_end": True,
        "on_close": True,
        "watermark": "2026-12-05T14:30:00Z"
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        weights_path = root / "weights_v2.json"
        state_path = root / "chain_state.json"

        weights_path.write_text(json.dumps(test_weights, indent=2))
        state_path.write_text(json.dumps(test_state, indent=2))

        result = subprocess.run(
            [sys.executable, "entry.py", str(weights_path), str(state_path)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent,
            check=False
        )

        assert result.returncode == 0, f"Tool failed:\n{result.stderr}"

        fixed_path = Path("fixed_weights.json")
        record_path = Path("ratification_record.json")

        assert fixed_path.exists(), "fixed_weights.json was not produced"
        assert record_path.exists(), "ratification_record.json was not produced"

        fixed = json.loads(fixed_path.read_text())
        record = json.loads(record_path.read_text())

        # Verify W-FIX-2 invariants
        assert fixed["model_a"]["frozen"] is True, "Weights not frozen"
        assert fixed["model_a"]["cadence"] == "chain-end", "Wrong cadence"
        assert "watermark" in fixed["model_a"], "Missing watermark"
        assert fixed["model_a"]["watermark"] == "2026-12-05T14:30:00Z"

        assert record["fix"] == "W-FIX-2"
        assert "s5" in record and "s10" in record
        assert record["s5"]["watermark"] == "2026-12-05T14:30:00Z"
        assert record["chain_end"] is True

        print("BATTERY PASS: weights-fix-cadence-chain-end implements W-FIX-2 correctly")
        print("  • Weights frozen within routing decision")
        print("  • Watermarked increments applied")
        print("  • Chain-end cadence respected")
        print("  • S5/S10 recorded")




# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("real-behaviour", lambda: (test_real_behaviour())),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
