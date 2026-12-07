#!/usr/bin/env python3
"""log-registrar — the dedicated sole-writer tool for the LOG index.

Settled in AQL-FORMAT-SPEC.md section 11b (Robb, 2026-12-03 02:03 CST;
Phoenix + Cami round 4): the log index has its OWN sole writer, on
the-wrench's pattern (validates + appends, append-only/supersede-only)
but separate from it — parameters are static configuration, logs are
dynamic operational telemetry; one writer for both would let a
parameter-plane failure freeze the log-plane, and the Journalist must
stay reader/composer, never the author of the schemas it reads. The
doc-registrar is the same pattern on its own plane; so is this one.

Discipline:
- Append-only / supersede-only. In-place edits do not exist. A supersede
  or retire lands as an appended record under the SAME LOG ID; readers
  fold (last record per ID wins).
- IDs: LOG: + 8 hex digits, assigned max+1 by this tool only, never
  reused, never recycled — a retired ID stays retired forever.
- CITATION-FACING: every record carries the one-character retirement bit
  (0 active / 1 retired) as its own field. A scaffold request cites the
  ID cold; a missing or retired record fails loud, nothing is created.
- Validation before append: every write cites its authorizing filing
  (filing_id + cites, wrench discipline); fields may not contain the
  wire separator ' | ' or newlines; writer must be an ACT:/CMP: ID;
  columns are name:form pairs whose forms come from the spec section 3
  menu; the floor must be the declared floor set; a path already held
  by an ACTIVE record cannot be registered twice (a retired path may
  re-register, under a NEW ID).
- Scaffold (spec section 11b procedure): resolve the shape record
  (missing/retired = fail loud, nothing created); check the destination
  path — occupied means ABORT loud unless the request carries an
  explicit clobber authorization (an authorized clobber preserves the
  occupant as <dest>.clobbered-<ts>, never deletes it); create the
  empty log; verify the result against the shape record (columns,
  order, forms, floor) — a mismatch is a scaffold failure, reported,
  and the created file is removed, not left standing. Scaffold never
  appends to the index; it is an operation on a record, logged Shape A.
- Resolution is read-only and lives in toolshop/shared/id_index.py
  (logs()/log()/log_citation_status()); this tool never resolves for
  consumers beyond its own fold.

SHAPE INDEX (Robb approved 2026-12-03 11:04 CST): this tool is also
the sole writer of the SHAPE index, beside the log index:
  system/shape-index.acl
Form: SHAPE:ID | COLUMNS | FLOOR | DISC | BIT | ORIGIN | TS
A shape is defined ONLY by its ordered columns (name:form pairs) plus
its floor. Identical column sets across logs share ONE shape record.
LOG records cite their shape: the LOG form is extended to 12 fields
with SHAPE inserted after COLUMNS (pre-migration 11-field records fold
with shape=None). MATCH RULE (mechanical): a LOG register/supersede is
valid only if its cited SHAPE exists, is ACTIVE, and the LOG record's
columns string equals the shape's columns string EXACTLY and its
floor equals the shape's floor EXACTLY. Payload extras a log line
carries after its floor keys are not columns and are not compared.
Duplicate active shape (same columns+floor) is REFUSED, pointing at
the existing SHAPE ID. A shape cited by any ACTIVE LOG record cannot
be retired or superseded (supersede/retire the citing LOGs first, or
mint a new shape) - both refused loud. No path/shape flag fields
exist (Robb 2026-12-03 10:57 CST ruling stands).

Index layout (dir from LOG_INDEX_DIR, default the ymfm system indexes):
  system/log-index.acl   (index of record, appended)
  system/shape-index.acl (shape index of record, appended)
Form: LOG:ID | NAME | VIEW | WRITER | COLUMNS | SHAPE | FLOOR | PATH |
      DISC | BIT | ORIGIN | TS  (12 fields; legacy records 11, no SHAPE)
COLUMNS: comma-separated name:form pairs, in order; form is one of
  typed-id / flag / flag-array / number / timestamp / hash /
  text-reference / inline-text (spec section 3).
FLOOR: the declared floor metadata set, exactly
  timestamp+component+view+string (spec sections 5/11b).

Usage: log_registrar.py <request.json>
  register : {"action":"register","name":...,"view":...,
              "writer":"CMP:...","columns":"ts:timestamp,...",
              "floor":"timestamp+component+view+string",
              "path":...,"disc":...,"filing_id":...,"cites":...}
  supersede: {"action":"supersede","log_id":"LOG:00000001",
              (any of name/view/writer/columns/floor/path/disc as
              overrides) "filing_id":...,"cites":...}
  retire   : {"action":"retire","log_id":"LOG:00000001",
              "filing_id":...,"cites":...}
  scaffold : {"action":"scaffold","log_id":"LOG:00000001",
              "dest":"/abs/path", ("clobber_authorization":true),
              "filing_id":...,"cites":...}
  register/supersede LOG requests must also carry "shape_id"
              ("SHAPE:........") citing an active shape whose
              columns+floor match exactly (see MATCH RULE above).
  shape_register : {"action":"shape_register","columns":...,
              "floor":...,"disc":...,"filing_id":...,"cites":...}
  shape_supersede: {"action":"shape_supersede","shape_id":...,
              (columns/floor/disc overrides),"filing_id":...,"cites":...}
  shape_retire   : {"action":"shape_retire","shape_id":...,
              "filing_id":...,"cites":...}
Prints one JSON outcome object. REFUSED outcomes write nothing.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_INDEX_DIR = "/home/blast-radius/workspace/indexes"
ID_RE = re.compile(r"^LOG:[0-9A-F]{8}$")
SHAPE_ID_RE = re.compile(r"^SHAPE:[0-9A-F]{8}$")
WRITER_RE = re.compile(r"^(ACT|CMP):[0-9A-F]{8}$")
COL_RE = re.compile(r"^[a-z0-9_]+:([a-z-]+)$")
FORMS = {"typed-id", "flag", "flag-array", "number", "timestamp",
         "hash", "text-reference", "inline-text"}
FLOOR_SET = "timestamp+component+view+string"
NFIELDS = 12
NFIELDS_LEGACY = 11
SHAPE_NFIELDS = 7


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def index_path(index_dir):
    return Path(index_dir) / "system" / "log-index.acl"


def shape_index_path(index_dir):
    return Path(index_dir) / "system" / "shape-index.acl"


def read_shape_records(path):
    """Fold the shape index: last record per ID wins."""
    records = {}
    max_n = 0
    if not path.exists():
        return records, max_n
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != SHAPE_NFIELDS or not SHAPE_ID_RE.match(parts[0]):
            continue
        records[parts[0]] = {"id": parts[0], "columns": parts[1],
                             "floor": parts[2], "disc": parts[3],
                             "bit": parts[4], "origin": parts[5],
                             "ts": parts[6]}
        max_n = max(max_n, int(parts[0].split(":")[1], 16))
    return records, max_n


def append_shape_record(path, rec):
    line = " | ".join([rec["id"], rec["columns"], rec["floor"],
                       rec["disc"], rec["bit"], rec["origin"],
                       rec["ts"]]) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


def validate_shape_citation(request, shape_records, columns, floor):
    """MATCH RULE: cited SHAPE must exist, be active, and match the
    LOG record's columns and floor EXACTLY. Returns refusal or None."""
    shape_id = request.get("shape_id")
    if not shape_id or not isinstance(shape_id, str) \
            or not SHAPE_ID_RE.match(shape_id):
        return (f"invalid shape_id {shape_id!r}: a LOG record must cite "
                f"its shape as SHAPE: + 8 hex (SHAPE index, "
                f"SHAPE-INDEX-BUILD@2026-12-03)")
    shape = shape_records.get(shape_id)
    if shape is None:
        return (f"unknown shape {shape_id}: no record in the shape "
                f"index - register the shape first (shape_register)")
    if shape["bit"] == "1":
        return (f"shape {shape_id} is retired: retired shapes fail loud "
                f"for new work; cite an active shape")
    if shape["columns"] != columns or shape["floor"] != floor:
        return (f"shape mismatch: LOG columns/floor do not exactly "
                f"match {shape_id} (shape columns={shape['columns']} "
                f"floor={shape['floor']}); registrar refuses mismatches")
    return None


def log_shape_a(tool_dir, fields):
    line = " ".join(f"{k}={v}" for k, v in fields.items())
    log_dir = Path(tool_dir) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / "log-registrar.log", "a", encoding="utf-8") as f:
        f.write(f"ts={now()} actor=log-registrar {line}\n")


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
        if len(parts) not in (NFIELDS, NFIELDS_LEGACY) \
                or not ID_RE.match(parts[0]):
            continue
        if len(parts) == NFIELDS:
            rec = {"id": parts[0], "name": parts[1], "view": parts[2],
                   "writer": parts[3], "columns": parts[4],
                   "shape": parts[5], "floor": parts[6],
                   "path": parts[7], "disc": parts[8],
                   "bit": parts[9], "origin": parts[10], "ts": parts[11]}
        else:
            rec = {"id": parts[0], "name": parts[1], "view": parts[2],
                   "writer": parts[3], "columns": parts[4],
                   "shape": None, "floor": parts[5], "path": parts[6],
                   "disc": parts[7], "bit": parts[8],
                   "origin": parts[9], "ts": parts[10]}
        records[parts[0]] = rec
        max_n = max(max_n, int(parts[0].split(":")[1], 16))
    return records, max_n


def bad_field(value):
    return (not isinstance(value, str) or not value.strip()
            or "|" in value or "\n" in value or "\r" in value)


def parse_columns(value):
    """Return the ordered [(name, form)] list, or None if malformed."""
    if bad_field(value):
        return None
    cols = []
    for item in value.split(","):
        m = COL_RE.match(item.strip())
        if not m or m.group(1) not in FORMS:
            return None
        cols.append((item.rsplit(":", 1)[0], m.group(1)))
    return cols or None


def validate_shape(name, view, writer, columns, floor, path, disc):
    """Return a refusal reason string, or None if the shape is valid."""
    for label, value in (("name", name), ("view", view),
                         ("path", path), ("disc", disc)):
        if bad_field(value):
            return (f"invalid {label}: must be non-empty text with no "
                    f"' | ' separator or newline")
    if not isinstance(writer, str) or not WRITER_RE.match(writer):
        return (f"invalid writer {writer!r}: the shape record's writer "
                f"is an ACT: or CMP: ID (reference by ID, never by name)")
    if parse_columns(columns) is None:
        return ("invalid columns: comma-separated name:form pairs, in "
                "order, each form from the spec section 3 menu "
                "(typed-id/flag/flag-array/number/timestamp/hash/"
                "text-reference/inline-text)")
    if floor != FLOOR_SET:
        return (f"invalid floor {floor!r}: the declared floor metadata "
                f"set is exactly {FLOOR_SET} (spec sections 5/11b) — a "
                f"declared set, never a sample line")
    return None


def append_record(path, rec):
    if rec.get("shape"):
        fields = [rec["id"], rec["name"], rec["view"], rec["writer"],
                  rec["columns"], rec["shape"], rec["floor"],
                  rec["path"], rec["disc"], rec["bit"], rec["origin"],
                  rec["ts"]]
    else:  # legacy pre-migration record (retire of an uncited record)
        fields = [rec["id"], rec["name"], rec["view"], rec["writer"],
                  rec["columns"], rec["floor"], rec["path"],
                  rec["disc"], rec["bit"], rec["origin"], rec["ts"]]
    line = " | ".join(fields) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


def do_register(request, path, records, max_n, origin, shape_records=None):
    fields = {k: request.get(k) for k in
              ("name", "view", "writer", "columns", "floor", "path",
               "disc")}
    reason = validate_shape(fields["name"], fields["view"],
                            fields["writer"], fields["columns"],
                            fields["floor"], fields["path"],
                            fields["disc"])
    if reason:
        return refuse(reason, request)
    reason = validate_shape_citation(request, shape_records or {},
                                     fields["columns"], fields["floor"])
    if reason:
        return refuse(reason, request)
    fields["shape"] = request.get("shape_id")
    for rec in records.values():
        if rec["path"] == fields["path"] and rec["bit"] == "0":
            return refuse(f"duplicate path: already registered active "
                          f"as {rec['id']}; supersede it or retire it "
                          f"first", request)
    log_id = f"LOG:{max_n + 1:08X}"
    rec = {"id": log_id, "bit": "0", "origin": origin, "ts": now(),
           **fields}
    append_record(path, rec)
    return {"outcome": "WRITTEN", "action": "register", "log_id": log_id,
            "slot": log_id}


def do_retire(request, path, current, origin):
    if current["bit"] == "1":
        return refuse(f"{current['id']} is already retired; retired IDs "
                      f"stay retired and are never recycled", request)
    rec = dict(current, bit="1", origin=origin, ts=now())
    append_record(path, rec)
    return {"outcome": "WRITTEN", "action": "retire",
            "log_id": current["id"]}


def do_supersede(request, path, current, origin, shape_records=None):
    if current["bit"] == "1":
        return refuse(f"cannot supersede {current['id']}: it is "
                      f"retired; register the log under a new ID",
                      request)
    merged = dict(current)
    for k in ("name", "view", "writer", "columns", "floor", "path",
              "disc"):
        if k in request:
            merged[k] = request[k]
    if "shape_id" in request:
        merged["shape"] = request["shape_id"]
    reason = validate_shape(merged["name"], merged["view"],
                            merged["writer"], merged["columns"],
                            merged["floor"], merged["path"],
                            merged["disc"])
    if reason:
        return refuse(reason, request)
    reason = validate_shape_citation(
        {"shape_id": merged.get("shape")}, shape_records or {},
        merged["columns"], merged["floor"])
    if reason:
        return refuse(reason, request)
    if all(merged[k] == current[k] for k in
           ("name", "view", "writer", "columns", "floor", "path",
            "disc")) and merged.get("shape") == current.get("shape"):
        return refuse("supersede changes nothing: every shape field "
                      "matches the current record", request)
    rec = dict(merged, bit="0",
               origin=origin + f" supersedes={current['ts']}", ts=now())
    append_record(path, rec)
    return {"outcome": "WRITTEN", "action": "supersede",
            "log_id": current["id"]}


def do_scaffold(request, current, tool_dir):
    log_id = current["id"]
    if current["bit"] == "1":
        return {"outcome": "REFUSED", "action": "scaffold",
                "reason": f"{log_id} is retired: a retired shape record "
                          f"fails loud for new work — nothing created"}
    dest_raw = request.get("dest")
    if bad_field(dest_raw):
        return refuse("invalid dest: a non-empty path is required",
                      request)
    dest = Path(dest_raw)
    preserved = None
    if dest.exists() or dest.is_symlink():
        if not request.get("clobber_authorization"):
            return {"outcome": "REFUSED", "action": "scaffold",
                    "reason": f"destination {dest} is occupied: scaffold "
                              f"aborts loud and never overwrites; "
                              f"proceeding requires an explicit clobber "
                              f"authorization in the request"}
        preserved = dest.with_name(
            dest.name + ".clobbered-" +
            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        dest.rename(preserved)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.touch(exist_ok=False)
    # Verify the result against the shape record (spec 11b step 4):
    # the created log is empty, and the record's declared columns /
    # floor / forms are exactly what a reader will scaffold from.
    cols = parse_columns(current["columns"])
    problems = []
    if not dest.exists() or dest.stat().st_size != 0:
        problems.append("created file is not a fresh empty log")
    if cols is None:
        problems.append("record columns do not parse against the "
                        "spec section 3 form menu")
    if current["floor"] != FLOOR_SET:
        problems.append("record floor is not the declared floor set")
    # SHAPE verification: the cited shape must exist, be active, and
    # match this record's columns+floor exactly (scaffold builds from
    # the shape ID the LOG record cites).
    shape_id = current.get("shape")
    if shape_id:
        import os as _os
        _sdir = _os.environ.get("LOG_INDEX_DIR", DEFAULT_INDEX_DIR)
        _shapes, _ = read_shape_records(shape_index_path(_sdir))
        _shape = _shapes.get(shape_id)
        if _shape is None:
            problems.append(f"cited shape {shape_id} not in shape index")
        elif _shape["bit"] == "1":
            problems.append(f"cited shape {shape_id} is retired")
        elif _shape["columns"] != current["columns"] \
                or _shape["floor"] != current["floor"]:
            problems.append(f"cited shape {shape_id} columns/floor do "
                            f"not match this LOG record")
    if problems:
        try:
            dest.unlink()
        except OSError:
            pass
        return {"outcome": "SCAFFOLD-FAILED", "action": "scaffold",
                "log_id": log_id,
                "reason": "verification against the shape record "
                          "failed: " + "; ".join(problems) +
                          " — created file removed, not left standing"}
    log_shape_a(tool_dir, {"event": "scaffold", "log_id": log_id,
                           "dest": str(dest),
                           "filing_id": request["filing_id"],
                           "cites": request["cites"]})
    outcome = {"outcome": "SCAFFOLDED", "action": "scaffold",
               "log_id": log_id, "dest": str(dest),
               "columns": [f"{n}:{f}" for n, f in cols],
               "floor": current["floor"], "verified": True}
    if preserved is not None:
        outcome["clobber_preserved"] = str(preserved)
    return outcome


def validate_shape_def(columns, floor, disc):
    if parse_columns(columns) is None:
        return ("invalid columns: comma-separated name:form pairs, in "
                "order, each form from the spec section 3 menu")
    if floor != FLOOR_SET:
        return (f"invalid floor {floor!r}: exactly {FLOOR_SET}")
    if bad_field(disc):
        return "invalid disc: non-empty text, no separator or newline"
    return None


def do_shape_register(request, spath, shape_records, smax, origin):
    reason = validate_shape_def(request.get("columns"),
                                request.get("floor"), request.get("disc"))
    if reason:
        return refuse(reason, request)
    for rec in shape_records.values():
        if rec["bit"] == "0" and rec["columns"] == request["columns"] \
                and rec["floor"] == request["floor"]:
            return refuse(f"duplicate shape: identical columns+floor "
                          f"already registered active as {rec['id']}; "
                          f"cite that SHAPE ID instead", request)
    shape_id = f"SHAPE:{smax + 1:08X}"
    rec = {"id": shape_id, "columns": request["columns"],
           "floor": request["floor"], "disc": request["disc"],
           "bit": "0", "origin": origin, "ts": now()}
    append_shape_record(spath, rec)
    return {"outcome": "WRITTEN", "action": "shape_register",
            "shape_id": shape_id, "slot": shape_id}


def _citing_logs(shape_id, records):
    return [r["id"] for r in records.values()
            if r.get("shape") == shape_id and r["bit"] == "0"]


def do_shape_supersede(request, spath, current, origin, records):
    if current["bit"] == "1":
        return refuse(f"cannot supersede {current['id']}: retired; "
                      f"register a new shape", request)
    citing = _citing_logs(current["id"], records)
    if citing:
        return refuse(f"cannot supersede {current['id']}: cited by "
                      f"active LOG records {','.join(sorted(citing))}; "
                      f"supersede those LOGs to a new shape first, or "
                      f"mint a new shape", request)
    merged = dict(current)
    for k in ("columns", "floor", "disc"):
        if k in request:
            merged[k] = request[k]
    reason = validate_shape_def(merged["columns"], merged["floor"],
                                merged["disc"])
    if reason:
        return refuse(reason, request)
    if all(merged[k] == current[k] for k in ("columns", "floor", "disc")):
        return refuse("shape supersede changes nothing", request)
    rec = dict(merged, bit="0",
               origin=origin + f" supersedes={current['ts']}", ts=now())
    append_shape_record(spath, rec)
    return {"outcome": "WRITTEN", "action": "shape_supersede",
            "shape_id": current["id"]}


def do_shape_retire(request, spath, current, origin, records):
    if current["bit"] == "1":
        return refuse(f"{current['id']} is already retired", request)
    citing = _citing_logs(current["id"], records)
    if citing:
        return refuse(f"cannot retire {current['id']}: cited by active "
                      f"LOG records {','.join(sorted(citing))}; a shape "
                      f"cited by an active LOG cannot be retired - "
                      f"supersede those LOGs first", request)
    rec = dict(current, bit="1", origin=origin, ts=now())
    append_shape_record(spath, rec)
    return {"outcome": "WRITTEN", "action": "shape_retire",
            "shape_id": current["id"]}


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if action not in ("register", "supersede", "retire", "scaffold",
                      "shape_register", "shape_supersede",
                      "shape_retire"):
        return refuse(f"unknown action {action!r}: the registrar only "
                      "appends registrations, supersessions and "
                      "retirements, and scaffolds from records; "
                      "in-place edits do not exist", request)
    if not request.get("filing_id"):
        return refuse("no filing_id: writes are authorized by a filing, "
                      "cited on the record", request)
    if not request.get("cites"):
        return refuse("no cites: every write cites the record/case "
                      "that authorizes it", request)
    path = index_path(index_dir)
    records, max_n = read_records(path)
    spath = shape_index_path(index_dir)
    shape_records, shape_max = read_shape_records(spath)
    origin = f"{request['filing_id']} via log-registrar"

    if action.startswith("shape_"):
        if action == "shape_register":
            outcome = do_shape_register(request, spath, shape_records,
                                        shape_max, origin)
        else:
            shape_id = request.get("shape_id")
            if not shape_id or not SHAPE_ID_RE.match(shape_id):
                return refuse(f"invalid shape_id {shape_id!r}: form is "
                              f"SHAPE: + 8 hex", request)
            scurrent = shape_records.get(shape_id)
            if scurrent is None:
                return refuse(f"cannot {action} {shape_id}: no "
                              f"registered shape under that ID", request)
            if action == "shape_supersede":
                outcome = do_shape_supersede(request, spath, scurrent,
                                             origin, records)
            else:
                outcome = do_shape_retire(request, spath, scurrent,
                                          origin, records)
        if outcome.get("outcome") == "WRITTEN":
            log_shape_a(tool_dir, {"event": "shape_index_append",
                                   "action": action,
                                   "shape_id": outcome["shape_id"],
                                   "filing_id": request["filing_id"],
                                   "cites": request["cites"]})
        return outcome

    if action == "register":
        outcome = do_register(request, path, records, max_n, origin,
                              shape_records)
    else:
        log_id = request.get("log_id")
        if not log_id or not ID_RE.match(log_id):
            return refuse(f"invalid log_id {log_id!r}: form is LOG: "
                          f"+ 8 hex", request)
        current = records.get(log_id)
        if current is None:
            return refuse(f"cannot {action} {log_id}: no registered "
                          f"record under that ID — fails loud, nothing "
                          f"created", request)
        if action == "retire":
            outcome = do_retire(request, path, current, origin)
        elif action == "supersede":
            outcome = do_supersede(request, path, current, origin,
                                   shape_records)
        else:
            outcome = do_scaffold(request, current, tool_dir)
    if outcome.get("outcome") == "WRITTEN":
        log_shape_a(tool_dir, {"event": "index_append", "action": action,
                               "log_id": outcome["log_id"],
                               "filing_id": request["filing_id"],
                               "cites": request["cites"]})
    return outcome


def main(argv):
    if len(argv) != 2:
        print(json.dumps({"outcome": "REFUSED",
                          "reason": "usage: log_registrar.py "
                                    "<request.json>"}))
        return 2
    with open(argv[1], encoding="utf-8") as f:
        request = json.load(f)
    index_dir = os.environ.get("LOG_INDEX_DIR", DEFAULT_INDEX_DIR)
    tool_dir = os.environ.get(
        "LOG_REGISTRAR_DIR",
        "/home/blast-radius/workspace/toolshop/log-registrar")
    outcome = process(request, index_dir, tool_dir)
    print(json.dumps(outcome, sort_keys=True))
    return 0 if outcome.get("outcome") in ("WRITTEN", "SCAFFOLDED") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
