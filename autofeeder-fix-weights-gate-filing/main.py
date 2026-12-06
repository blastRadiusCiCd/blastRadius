#!/usr/bin/env python3
"""
autofeeder-fix-weights-gate-filing entrypoint.

Implements AF-FIX-5 weights-matrix gate:
- Coordinator-only classes are never filed to the paid executor.
- Any class with competence < 2.0 skips the paid executor.
Pure stdlib implementation. Reads JSON from stdin or first argument.
"""

import sys
import json
from typing import Dict, Any, Tuple


def apply_weights_gate(weights_matrix: Dict[str, Any], manifest: Dict[str, Any]) -> Tuple[bool, str]:
    """Return (should_file_to_grok, reason)."""
    # Coordinator-only rule takes precedence
    if manifest.get("phoenix_only") is True or manifest.get("is_phoenix_only") is True:
        return False, "phoenix-only classes never filed to the paid executor"

    competence = weights_matrix.get("class_competence", 0.0)
    try:
        competence = float(competence)
    except (TypeError, ValueError):
        competence = 0.0

    if competence < 2.0:
        return False, f"class competence {competence:.1f} < 2.0 threshold (AF-FIX-5, S12)"

    return True, "weights gate passed (AF-FIX-5, S12)"


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    weights_matrix = data.get("weights_matrix") or data.get("weights", {})
    manifest = data.get("manifest") or data.get("paid_manifest", data)

    should_file, reason = apply_weights_gate(weights_matrix, manifest)

    result = {
        "should_file_to_grok": should_file,
        "gate_decision": "pass" if should_file else "skip",
        "reason": reason,
        "af_fix": "AF-FIX-5",
        "record": "S12"
    }

    print(json.dumps(result, indent=2))
