#!/usr/bin/env python3
"""doc-registrar — the dedicated registrar for the DOC (document/evidence) index.

Wrench-pattern, separate plane (INDEX-NEEDS-2026-12-03 row 1): artifacts are
dynamic operational output, not static configuration, so the parameter index's
writer (the-wrench) does not own them, and the Journalist must not author what
it resolves. This tool is the DOC index's sole writer.

Discipline:
- Append-only / supersede-only. In-place edits do not exist. A supersede or
  retire lands as an appended record under the SAME DOC ID; readers fold
  (last record per ID wins).
- IDs: DOC: + 8 hex digits, assigned max+1 by this tool only, never reused,
  never recycled — a retired ID stays retired forever.
- CITATION-FACING: every record carries the one-character retirement bit
  (0 active / 1 retired) as its own field (Robb, 2026-12-03). Retired
  documents stay citable for history, excluded from new work.
- Validation before append: every write cites its authorizing filing
  (filing_id + cites, wrench discipline); fields may not contain the wire
  separator ' | ' or newlines; a resource already held by an ACTIVE record
  cannot be registered twice (a retired resource may re-register, under a
  NEW ID).
- Resolution is read-only and lives in toolshop/shared/id_index.py
  (docs()/doc()/doc_retired()); this tool never resolves for consumers.

Index layout (dir from DOC_INDEX_DIR, default the ymfm system indexes):
  system/doc-index.acl   (index of record, appended)
Form: DOC:ID | NAME | KIND | RESOURCE | BIT | ORIGIN | TS

Usage: doc_registrar.py <request.json>
  register : {"action":"register","name":...,"kind":...,"resource":...,
              "filing_id":...,"cites":...}
  supersede: {"action":"supersede","doc_id":"DOC:00000001","resource":...,
              (name/kind optional overrides) "filing_id":...,"cites":...}
  retire   : {"action":"retire","doc_id":"DOC:00000001",
              "filing_id":...,"cites":...}
Prints one JSON outcome object. REFUSED outcomes write nothing.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_INDEX_DIR = "/home/blast-radius/workspace/indexes"
ID_RE = re.compile(r"^DOC:[0-9A-F]{8}$")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def index_path(index_dir):
    return Path(index_dir) / "system" / "doc-index.acl"


def log_shape_a(tool_dir, fields):
    line = " ".join(f"{k}={v}" for k, v in fields.items())
    log_dir = Path(tool_dir) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / "doc-registrar.log", "a", encoding="utf-8") as f:
        f.write(f"ts={now()} actor=doc-registrar {line}\n")


def refuse(reason, request):
    return {"outcome": "REFUSED", "reason": reason,
            "action": request.get("action")}


def read_records(path):
    """Fold the index: last record per ID wins. Returns (records, max_n)."""
    records = {}
    max_n = 0
    if not path.exists():
        return records, max_n
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 7 or not ID_RE.match(parts[0]):
            continue
        rec = {"id": parts[0], "name": parts[1], "kind": parts[2],
               "resource": parts[3], "bit": parts[4],
               "origin": parts[5], "ts": parts[6]}
        records[parts[0]] = rec
        max_n = max(max_n, int(parts[0].split(":")[1], 16))
    return records, max_n


def bad_field(value):
    return (not isinstance(value, str) or not value.strip()
            or "|" in value or "\n" in value or "\r" in value)


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if action not in ("register", "supersede", "retire"):
        return refuse(f"unknown action {action!r}: the registrar only "
                      "appends registrations, supersessions and "
                      "retirements; in-place edits do not exist", request)
    if not request.get("filing_id"):
        return refuse("no filing_id: writes are authorized by a filing, "
                      "cited on the record", request)
    if not request.get("cites"):
        return refuse("no cites: every write cites the record/case that "
                      "authorizes it", request)
    path = index_path(index_dir)
    records, max_n = read_records(path)
    origin = f"{request['filing_id']} via doc-registrar"

    if action == "register":
        name, kind, resource = (request.get("name"), request.get("kind"),
                                request.get("resource"))
        for label, value in (("name", name), ("kind", kind),
                             ("resource", resource)):
            if bad_field(value):
                return refuse(f"invalid {label}: must be non-empty text "
                              "with no ' | ' separator or newline", request)
        for rec in records.values():
            if rec["resource"] == resource and rec["bit"] == "0":
                return refuse(f"duplicate resource: already registered "
                              f"active as {rec['id']}; supersede it or "
                              "retire it first", request)
        doc_id = f"DOC:{max_n + 1:08X}"
        line = " | ".join([doc_id, name, kind, resource, "0", origin,
                           now()]) + "\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
        log_shape_a(tool_dir, {"event": "index_append",
                               "action": "register", "doc_id": doc_id,
                               "filing_id": request["filing_id"],
                               "cites": request["cites"]})
        return {"outcome": "WRITTEN", "action": "register",
                "doc_id": doc_id, "slot": doc_id}

    doc_id = request.get("doc_id")
    if not doc_id or not ID_RE.match(doc_id):
        return refuse(f"invalid doc_id {doc_id!r}: form is DOC: + 8 hex",
                      request)
    current = records.get(doc_id)
    if current is None:
        return refuse(f"cannot {action} {doc_id}: no registered record "
                      "under that ID", request)
    if action == "retire":
        if current["bit"] == "1":
            return refuse(f"{doc_id} is already retired; retired IDs stay "
                          "retired and are never recycled", request)
        line = " | ".join([doc_id, current["name"], current["kind"],
                           current["resource"], "1", origin, now()]) + "\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
        log_shape_a(tool_dir, {"event": "index_append", "action": "retire",
                               "doc_id": doc_id,
                               "filing_id": request["filing_id"],
                               "cites": request["cites"]})
        return {"outcome": "WRITTEN", "action": "retire", "doc_id": doc_id}
    # supersede
    if current["bit"] == "1":
        return refuse(f"cannot supersede {doc_id}: it is retired; "
                      "register the document under a new ID", request)
    name = request.get("name", current["name"])
    kind = request.get("kind", current["kind"])
    resource = request.get("resource", current["resource"])
    for label, value in (("name", name), ("kind", kind),
                         ("resource", resource)):
        if bad_field(value):
            return refuse(f"invalid {label}: must be non-empty text with "
                          "no ' | ' separator or newline", request)
    if (name, kind, resource) == (current["name"], current["kind"],
                                  current["resource"]):
        return refuse("supersede changes nothing: name, kind and resource "
                      "all match the current record", request)
    line = " | ".join([doc_id, name, kind, resource, "0",
                       origin + f" supersedes={current['ts']}",
                       now()]) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
    log_shape_a(tool_dir, {"event": "index_append", "action": "supersede",
                           "doc_id": doc_id,
                           "filing_id": request["filing_id"],
                           "cites": request["cites"]})
    return {"outcome": "WRITTEN", "action": "supersede", "doc_id": doc_id}


def main(argv):
    if len(argv) != 2:
        print(json.dumps({"outcome": "REFUSED",
                          "reason": "usage: doc_registrar.py <request.json>"}))
        return 2
    with open(argv[1], encoding="utf-8") as f:
        request = json.load(f)
    index_dir = os.environ.get("DOC_INDEX_DIR", DEFAULT_INDEX_DIR)
    tool_dir = os.environ.get(
        "DOC_REGISTRAR_DIR",
        "/home/blast-radius/workspace/toolshop/doc-registrar")
    outcome = process(request, index_dir, tool_dir)
    print(json.dumps(outcome, sort_keys=True))
    return 0 if outcome.get("outcome") == "WRITTEN" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
