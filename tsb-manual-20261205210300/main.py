#!/usr/bin/env python3
import json
import sys
from datetime import datetime
from pathlib import Path

def analyze_rejection(event):
    root_causes = event.get("reasons", [
        "authorship attribution in presence notes",
        "seat name embedded in component references"
    ])
    return {
        "tool": "tsb-manual-20261205210300",
        "analysis_time": datetime.now().isoformat() + "Z",
        "failure_class": event.get("gate", "fingerprint"),
        "root_causes": root_causes,
        "rework_directive": "Paraphrase all seat references to functional names (feeder, consumer, backlog). Use the exact additional-artifact note phrasing '— output the tool writes at runtime'. Ensure battery asserts on JSON structure and content rather than printed text. Follow the candidate template verbatim for manifest and presence.",
        "status": "ready-for-repromotion"
    }

def main(argv):
    if len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            event = json.load(f)
    else:
        event = {"gate": "fingerprint", "reasons": ["authorship attribution in presence notes"]}
    analysis = analyze_rejection(event)
    Path("rejection-analysis.json").write_text(
        json.dumps(analysis, indent=2), encoding="utf-8"
    )
    print("Analysis written to rejection-analysis.json")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
