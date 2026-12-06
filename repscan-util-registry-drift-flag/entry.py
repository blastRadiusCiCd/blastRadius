#!/usr/bin/env python3
"""Entry point for repscan-util-registry-drift-flag.

Deterministic handler for the repeated util-registry-drift-flag pattern.
Stdlib only.
"""

import sys
import json
from datetime import datetime
from typing import Any, Dict, List


def detect_registry_drift(utilization_input: Any, registry_input: Any) -> List[Dict[str, Any]]:
    """Core detection logic for registry drift."""
    # Normalize inputs
    if isinstance(utilization_input, dict):
        activities = (utilization_input.get('activities') or
                     utilization_input.get('utilization') or
                     utilization_input.get('data') or [])
    else:
        activities = utilization_input if isinstance(utilization_input, list) else []

    if isinstance(registry_input, dict):
        tools = (registry_input.get('tools') or
                registry_input.get('registered_tools') or
                registry_input.get('registry') or [])
    else:
        tools = registry_input if isinstance(registry_input, list) else []

    registered_set = set()
    for item in tools:
        if isinstance(item, dict):
            registered_set.add(item.get('name') or item.get('subject') or str(item))
        else:
            registered_set.add(str(item))

    events: List[Dict[str, Any]] = []

    for activity in activities:
        if not isinstance(activity, dict):
            continue

        subject = activity.get('subject') or activity.get('name')

        if subject == 'util-registry-drift-flag':
            events.append({
                "type": "util_registry_drift_flag",
                "fingerprint": "87e847620049cc55",
                "severity": "medium",
                "message": "Registry drift detected in utilization activity. Reconciliation required.",
                "recommended_action": "Run registry sync procedure",
                "handled_by": "repscan-util-registry-drift-flag",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            })
        elif subject and subject not in registered_set:
            events.append({
                "type": "unregistered_utilization",
                "subject": subject,
                "severity": "low",
                "message": f"Subject '{subject}' appears in utilization but is not present in registry."
            })

    return events


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python3 entry.py <utilization.json> <registry.json>", file=sys.stderr)
        print("DRIFT_ERROR", file=sys.stderr)
        return 2

    try:
        with open(sys.argv[1], encoding='utf-8') as f:
            utilization_data = json.load(f)
        with open(sys.argv[2], encoding='utf-8') as f:
            registry_data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Input error: {e}", file=sys.stderr)
        print("DRIFT_ERROR", file=sys.stderr)
        return 2

    drift_events = detect_registry_drift(utilization_data, registry_data)

    report = {
        "tool": "repscan-util-registry-drift-flag",
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "drift_detected": len(drift_events) > 0,
        "event_count": len(drift_events),
        "events": drift_events,
        "summary": f"Detected {len(drift_events)} drift event(s)."
    }

    json.dump(report, sys.stdout, indent=2)
    print(file=sys.stdout)

    status = "DRIFT_DETECTED" if drift_events else "NO_DRIFT"
    print(status, file=sys.stderr)

    return 1 if drift_events else 0


if __name__ == "__main__":
    sys.exit(main())
