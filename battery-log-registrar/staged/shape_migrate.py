#!/usr/bin/env python3
"""SHAPE migration driver — run ONLY on ymfm, against the live indexes.

Groups folded active LOG records by (columns, floor) in LOG ID order,
registers one SHAPE per distinct set via the registrar, then supersedes
each LOG with only its shape_id (supersede-and-cite; no other field
changes). Prints a JSON summary mapping.
"""
import json
import subprocess
import sys
from pathlib import Path

REGISTRAR = "/home/blast-radius/workspace/toolshop/log-registrar/log_registrar.py"
sys.path.insert(0, "/home/blast-radius/workspace/toolshop/shared")
import id_index

BASE = {"filing_id": "SHAPE-INDEX-BUILD@2026-12-03",
        "cites": "Robb 2026-12-03 11:04 CST approval; HANDOVER-2026-12-03-1101 open item 1"}
DISC = "AQL-FORMAT-SPEC@2026-12-03 append-only"
REQ = Path("/tmp/shape-migrate-req.json")


def run(req):
    REQ.write_text(json.dumps(req))
    out = subprocess.run([sys.executable, REGISTRAR, str(REQ)],
                         capture_output=True, text=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


logs = id_index.logs()
active = {k: v for k, v in logs.items() if v["bit"] == "0"}
print(f"active LOG records: {len(active)}", file=sys.stderr)

groups = {}
for log_id in sorted(active):
    rec = active[log_id]
    groups.setdefault((rec["columns"], rec["floor"]), []).append(log_id)

shape_map = {}
for (columns, floor), members in groups.items():
    o = run({**BASE, "action": "shape_register", "columns": columns,
             "floor": floor, "disc": DISC})
    if o.get("outcome") != "WRITTEN":
        print(json.dumps({"error": "shape_register failed", "detail": o}))
        sys.exit(1)
    shape_map[o["shape_id"]] = {"columns": columns, "floor": floor,
                                "logs": members}

migrated = []
for log_id in sorted(active):
    rec = active[log_id]
    shape_id = next(sid for sid, m in shape_map.items()
                    if m["columns"] == rec["columns"] and m["floor"] == rec["floor"])
    o = run({**BASE, "action": "supersede", "log_id": log_id,
             "shape_id": shape_id})
    if o.get("outcome") != "WRITTEN":
        print(json.dumps({"error": "supersede failed", "log_id": log_id, "detail": o}))
        sys.exit(1)
    migrated.append(log_id)

print(json.dumps({"shapes": shape_map, "migrated": migrated,
                  "migrated_count": len(migrated)}, indent=1))
