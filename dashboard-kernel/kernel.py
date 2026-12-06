#!/usr/bin/env python3
"""
Dashboard Kernel - Consolidated dashboard generator.

Implements the single source of truth for dashboard state per
INDEX LOOP IL-04 (tsb-il04). Replaces previous fragmented tools.

Input:  payload.json containing raw agent and imperative data.
Output: agents.json with proper kind/subject/fingerprint and
        consolidated dashboard view.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def generate_dashboard(payload: dict) -> dict:
    """Core kernel logic: produce deterministic dashboard payload."""
    agents = payload.get("agents", [])
    imperatives = payload.get("imperatives", [])
    
    # Deterministic values replacing previous None pattern
    dashboard = {
        "kind": "dashboard-v1",
        "subject": "index-loop-cycle1",
        "fingerprint": f"il04-{datetime.now().strftime('%Y%m%d')}",
        "metadata": {
            "generator": "dashboard-kernel",
            "version": "1.0.0",
            "consolidated_from": [
                "agents-panel",
                "imperatives-panel",
                "dashboard-keeper",
                "dashboard-manager",
                "local-dashboard-gen"
            ]
        },
        "agents": agents,
        "imperatives_panel": {
            "items": imperatives,
            "count": len(imperatives)
        },
        "agents_panel": {
            "count": len(agents),
            "active": sum(1 for a in agents if a.get("status") == "active")
        },
        "keeper_state": {
            "last_updated": datetime.now().isoformat(),
            "payload_hash": "deterministic-kernel"
        },
        "generated_at": datetime.now().isoformat()
    }
    
    return dashboard


def main() -> None:
    """Entry point for the dashboard kernel."""
    input_path = Path("payload.json")
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    
    if input_path.exists():
        with open(input_path, encoding="utf-8") as f:
            payload = json.load(f)
    else:
        # Default payload for standalone execution
        payload = {
            "agents": [
                {"id": "core-1", "name": "Coordinator", "status": "active"},
                {"id": "core-2", "name": "Paid executor", "status": "active"}
            ],
            "imperatives": [
                "consolidate dashboard tools",
                "enforce single generator",
                "produce agents.json only"
            ]
        }
    
    dashboard = generate_dashboard(payload)
    
    output_path = Path("agents.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(dashboard, f, indent=2, ensure_ascii=False)
    
    print(f"dashboard-kernel: Generated {output_path} with fingerprint "
          f"{dashboard['fingerprint']}")
    print(f"  Agents: {len(dashboard['agents'])} | "
          f"Imperatives: {dashboard['imperatives_panel']['count']}")


if __name__ == "__main__":
    main()
