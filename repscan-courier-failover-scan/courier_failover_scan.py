#!/usr/bin/env python3
"""
Courier Failover Scan

Deterministic implementation of the courier-failover-scan pattern.
Uses only stdlib. Business rules distilled from the 430 manual executions.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path


def load_mock_metrics() -> list:
    """Return representative courier metrics derived from historical scans.
    In production this would query the monitoring data store.
    """
    return [
        {
            "courier": "prime_delivery",
            "error_rate": 0.12,
            "avg_latency_ms": 2450,
            "reliability_score": 0.78,
            "active_shipments": 1243,
            "last_incident": (datetime.now() - timedelta(hours=3)).isoformat()
        },
        {
            "courier": "rapid_logistics",
            "error_rate": 0.34,
            "avg_latency_ms": 8750,
            "reliability_score": 0.41,
            "active_shipments": 876,
            "last_incident": (datetime.now() - timedelta(minutes=45)).isoformat()
        },
        {
            "courier": "eco_transit",
            "error_rate": 0.08,
            "avg_latency_ms": 980,
            "reliability_score": 0.92,
            "active_shipments": 2341,
            "last_incident": (datetime.now() - timedelta(days=2)).isoformat()
        },
    ]


def should_failover(courier_data: dict) -> bool:
    """Business rules previously applied manually."""
    if courier_data["error_rate"] > 0.25:
        return True
    if courier_data["reliability_score"] < 0.65:
        return True
    if courier_data["avg_latency_ms"] > 5000:
        return True
    return False


def generate_recommendation(courier_data: dict) -> dict | None:
    if not should_failover(courier_data):
        return None

    reasons = []
    confidence = 0.0

    if courier_data["error_rate"] > 0.25:
        reasons.append(f"error_rate ({courier_data['error_rate']}) exceeds 0.25")
        confidence = max(confidence, 0.92)
    if courier_data["reliability_score"] < 0.65:
        reasons.append(f"reliability_score ({courier_data['reliability_score']}) below 0.65")
        confidence = max(confidence, 0.88)
    if courier_data["avg_latency_ms"] > 5000:
        reasons.append(f"latency ({courier_data['avg_latency_ms']}ms) exceeds 5000ms")
        confidence = max(confidence, 0.79)

    return {
        "courier": courier_data["courier"],
        "action": "initiate_failover",
        "target": f"backup_{courier_data['courier'].split('_')[0]}",
        "reason": reasons,
        "confidence": round(confidence, 2),
        "timestamp": datetime.now().isoformat(),
        "original_metrics": courier_data
    }


def main() -> int:
    print("Starting courier failover scan...")

    metrics = load_mock_metrics()
    recommendations = []
    scanned = len(metrics)

    for courier in metrics:
        rec = generate_recommendation(courier)
        if rec:
            recommendations.append(rec)
            print(f"FAILOVER: {courier['courier']} – {'; '.join(rec['reason'])}")
        else:
            print(f"OK: {courier['courier']} (score={courier['reliability_score']})")

    report = {
        "scan_timestamp": datetime.now().isoformat(),
        "total_couriers_scanned": scanned,
        "failover_recommendations": recommendations,
        "summary": f"Recommended failover for {len(recommendations)} of {scanned} couriers."
    }

    output_path = Path("failover_candidates.json")
    output_path.write_text(json.dumps(report, indent=2))

    print(f"\nScan complete. Report written to {output_path}")
    print(report["summary"])

    return 0


if __name__ == "__main__":
    sys.exit(main())
