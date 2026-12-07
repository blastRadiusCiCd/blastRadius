#!/usr/bin/env python3
"""Journalist Lens — ratified Shape B library (ladder-ratification-2026-11-29 §8).

Thin in-process read library. No service, no summary.json, no middleman.
Every read is logged with full provenance to the append-only read-log.
View definitions live in toolshop/journalist/views/ and are ratified artifacts.
"""
import json
import hashlib
from datetime import datetime
from pathlib import Path

ACL_PATH = Path.home() / "workspace/toolshop/journalist/acl.jsonl"
READ_LOG = Path.home() / "workspace/toolshop/journalist/read-log.jsonl"

def read_view(view_id: str, version: str = "1", parameters: dict = None, watermark: str = None):
    """Read a ratified view definition over the ACL. All reads are logged."""
    if parameters is None:
        parameters = {}
    if watermark is None:
        watermark = "latest"

    acl = []
    if ACL_PATH.exists():
        with open(ACL_PATH, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    acl.append(json.loads(line.strip()))

    # View application is driven by the ratified definition (simplified filter here).
    result = [r for r in acl if r.get("view") == view_id]
    result_json = json.dumps(result, sort_keys=True)
    result_hash = hashlib.sha256(result_json.encode("utf-8")).hexdigest()[:16]

    log_entry = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "view_id": view_id,
        "version": version,
        "parameters": parameters,
        "watermark": watermark,
        "row_count": len(result),
        "result_hash": result_hash,
        "reader": "weights-update"
    }
    READ_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(READ_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")

    return result


if __name__ == "__main__":
    print("Lens library ready.")
