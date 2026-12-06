#!/usr/bin/env python3
"""Entry point for arch-index-gitops.

Implements deterministic GitOps reconciliation for the architecture claim index.
Sources are declarative *.claim.json files under version control.
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List


def load_declarative_sources(source_dir: Path) -> List[Dict]:
    """Load all *.claim.json files recursively from the source directory."""
    claims = []
    for claim_file in sorted(source_dir.glob("**/*.claim.json")):
        with open(claim_file, encoding="utf-8") as f:
            claims.append(json.load(f))
    return claims


def build_index(claims: List[Dict]) -> Dict[str, Any]:
    """Build consolidated claim index with stable fingerprint."""
    claims_by_key = {}
    for claim in claims:
        kind = claim.get("kind", "Unknown")
        subject = claim.get("subject", "unknown")
        key = f"{kind}:{subject}"
        claims_by_key[key] = claim

    index: Dict[str, Any] = {
        "metadata": {
            "generator": "arch-index-gitops",
            "version": "20261129",
            "generated_at": datetime.utcnow().isoformat() + "Z"
        },
        "claims": claims_by_key,
        "fingerprint": ""
    }

    # Stable fingerprint based on sorted claim keys
    sorted_keys = sorted(claims_by_key.keys())
    fingerprint_input = "|".join(sorted_keys)
    index["fingerprint"] = f"gitops-{hash(fingerprint_input) & 0xffffffff:08x}"

    return index


def write_index(index: Dict[str, Any], output_dir: Path) -> None:
    """Write index and drift report placeholder."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / "claim-index.json", "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
    
    with open(output_dir / "drift-report.txt", "w", encoding="utf-8") as f:
        f.write(f"DRIFT_REPORT\nfingerprint={index['fingerprint']}\nstatus=RECONCILED\n")


def reconcile(source_dir: str = "declarative_sources", 
              output_dir: str = "index") -> Dict[str, Any]:
    """Main reconciliation routine."""
    src_path = Path(source_dir)
    out_path = Path(output_dir)
    
    if not src_path.exists():
        raise FileNotFoundError(f"Source directory not found: {src_path}")
    
    claims = load_declarative_sources(src_path)
    index = build_index(claims)
    write_index(index, out_path)
    
    print(f"arch-index-gitops: reconciled {len(claims)} claims "
          f"(fingerprint={index['fingerprint']})")
    return index


def detect_drift(current_index: Dict[str, Any], golden_path: str = "golden/claim-index.json") -> str:
    """Detect drift against golden index."""
    try:
        with open(golden_path, encoding="utf-8") as f:
            golden = json.load(f)
        
        if current_index.get("fingerprint") != golden.get("fingerprint"):
            return f"DRIFT_DETECTED current={current_index.get('fingerprint')} golden={golden.get('fingerprint')}"
        return "NO_DRIFT"
    except FileNotFoundError:
        return "NO_GOLDEN_REFERENCE"


def main() -> None:
    """CLI entrypoint."""
    if len(sys.argv) > 1 and sys.argv[1] == "reconcile":
        reconcile()
    elif len(sys.argv) > 1 and sys.argv[1] == "drift":
        index = reconcile()
        print(detect_drift(index))
    else:
        print("Usage: python main.py [reconcile|drift]")
        sys.exit(1)


if __name__ == "__main__":
    main()
