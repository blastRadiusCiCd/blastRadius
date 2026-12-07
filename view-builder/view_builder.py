#!/usr/bin/env python3
"""view-builder — constructs view definitions from specification and source data.

Deterministic: identical inputs produce identical outputs. Performs governance scan
against existing definitions. Writes registration material, parameter records if
needed, preview, and handoff document to the designated directory.
"""
import hashlib
import json
import os
import re
import sys

SERVER = "CMP:00000017"
QUEUE_LINE = re.compile(
    r"^(QUEUE:\d{8}) \| (APP:\d{8}) \| ([^|]+) \| (.*)$")
VIEW_LINE = re.compile(r"^(VIEW:\d{8}) \| ")


def defect(msg):
    return {"outcome": "REFUSED", "defects": [msg]}


def parse_queue_source(path):
    entries, defects, seen = [], [], set()
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for n, line in enumerate(lines, 1):
        if not line.startswith("QUEUE:"):
            continue
        m = QUEUE_LINE.match(line)
        if not m:
            defects.append(f"line {n}: malformed queue entry: {line[:80]}")
            continue
        qid, app, state, text = m.groups()
        if qid in seen:
            defects.append(f"line {n}: duplicate queue ID {qid}")
            continue
        seen.add(qid)
        tag = "-"
        tm = re.match(r"\[(DO|TEST)\]\s*", text)
        if tm:
            tag = tm.group(1)
        entries.append({"id": qid, "appendage": app,
                        "state": state.strip(), "tag": tag,
                        "text_ref": f"{os.path.basename(path)}#{qid}"})
    if not entries and not defects:
        defects.append("source contains no queue entries")
    return entries, defects


SOURCE_PARSERS = {"queue_file": parse_queue_source}


def encode_entry(entry, values):
    out = []
    for v in values:
        kind = v["kind"]
        if kind == "field":
            out.append(entry[v["from"]])
        elif kind == "tag":
            out.append(entry["tag"])
        elif kind == "text_ref":
            out.append(entry["text_ref"])
        elif kind == "const":
            out.append(v["value"])
        else:
            raise ValueError(kind)
    return ":".join(out)


def scan(view_index_path, name, source_cite, shape, value_sig):
    if not view_index_path:
        return {"verdict": "CLEAR", "note": "no view index supplied"}
    active = {}
    for line in open(view_index_path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not VIEW_LINE.match(line):
            continue
        fields = [x.strip() for x in line.split(" | ")]
        if len(fields) < 8:
            continue
        vid, vname, vlist, _srv, bit, _state, origin, _ts = fields[:8]
        if bit == "1":
            active.pop(vname, None)
            continue
        active[vname] = {"id": vid, "values": vlist, "origin": origin}
    for vname, rec in active.items():
        o = rec["origin"]
        src = re.search(r"source=([^;\s\]]+)", o)
        shp = re.search(r"shape=([^;\s\]]+)", o)
        if vname == name:
            return {"verdict": "DUPLICATE", "survivor": rec["id"],
                    "reason": f"name {name} already active"}
        if src and src.group(1) == source_cite:
            if shp and shp.group(1) == shape:
                if rec["values"] == value_sig:
                    return {"verdict": "DUPLICATE", "survivor": rec["id"],
                            "reason": "identical source+values+shape"}
                return {"verdict": "COLLAPSE-INTO", "survivor": rec["id"],
                        "reason": "same source+shape, different values"}
    return {"verdict": "CLEAR"}


def build(spec, out_dir):
    defects = []
    for key in ("view_name", "owner", "source", "values", "shape",
                "filing_id", "cites", "ts"):
        if key not in spec:
            defects.append(f"spec missing required field: {key}")
    if defects:
        return defect("; ".join(defects))
    src = spec["source"]
    parser = SOURCE_PARSERS.get(src.get("kind"))
    if not parser:
        return defect(f"unknown source kind: {src.get('kind')}")
    if not os.path.isfile(src.get("path", "")):
        return defect(f"source path not found: {src.get('path')}")
    for v in spec["values"]:
        if v.get("kind") not in ("field", "tag", "text_ref", "const",
                                 "param"):
            defects.append(f"value {v.get('name')}: unknown kind "
                           f"{v.get('kind')}")
        if v.get("kind") == "field" and "from" not in v:
            defects.append(f"value {v.get('name')}: field value needs from")
        if v.get("kind") == "const" and "value" not in v:
            defects.append(f"value {v.get('name')}: const value needs value")
    params = spec.get("parameters", [])
    pnames = [p["name"] for p in params]
    if len(pnames) != len(set(pnames)):
        defects.append("duplicate parameter names in spec")
    for v in spec["values"]:
        if v.get("kind") == "param" and v.get("name") not in pnames:
            defects.append(f"value {v.get('name')}: param not declared")
    if defects:
        return defect("; ".join(defects))

    entries, src_defects = parser(src["path"])
    if src_defects:
        return {"outcome": "REFUSED", "defects": src_defects}
    if src.get("require_ids"):
        have = {e["id"] for e in entries}
        for rid in src["require_ids"]:
            if rid not in have:
                return defect(f"required source ID absent: {rid}")

    os.makedirs(out_dir, exist_ok=True)
    ts = spec["ts"]

    param_lines, slot_of = [], {}
    for i, p in enumerate(params, 1):
        slot = f"IDX:NEW-{i:02d}"
        slot_of[p["name"]] = slot
        param_lines.append(
            f"{slot} | {p['name']} | {p['class']} | {p['value']} | 0 | "
            f"ACTIVE | {spec['filing_id']} | {ts}")

    value_ids = []
    for v in spec["values"]:
        if v["kind"] == "param":
            value_ids.append(slot_of[v["name"]])
    value_list = "[" + ",".join(value_ids) + "]"

    source_cite = src.get("cite") or os.path.basename(src["path"])
    origin = (f"owner={spec['owner']};source={source_cite};"
              f"shape={spec['shape']};{spec['cites']}")
    view_line = (f"VIEW:NEW | {spec['view_name']} | {value_list} | "
                 f"{SERVER} | 0 | ACTIVE | {origin} | {ts}")
    scan_result = scan(spec.get("view_index"), spec["view_name"],
                       source_cite, spec["shape"], value_list)
    registrable = scan_result["verdict"] == "CLEAR"

    reg_owner = spec["owner"] if re.match(
        r"^(ACT|CMP):[0-9A-Fa-f]{8}$", spec["owner"]) else "UNKNOWN"
    shape_fields = [v["name"] for v in spec["values"]]
    request = {
        "action": "register",
        "filing_id": spec["filing_id"],
        "cites": spec["cites"],
        "view_record": view_line,
        "name": spec["view_name"],
        "value_list": value_ids,
        "server": SERVER,
        "owner": spec["owner"],
        "registrar_owner": reg_owner,
        "source": source_cite,
        "shape": spec["shape"],
        "registrar_scan_request": {
            "action": "scan", "name": spec["view_name"],
            "source": source_cite, "values": value_ids,
            "shape": shape_fields},
        "scan": scan_result,
        "registrable": registrable,
    }

    header = []
    for p in params:
        header.append(f"{p['name']}={p['value']}")
    rows = [encode_entry(e, [v for v in spec["values"]
                             if v["kind"] != "param"])
            for e in entries]
    preview = ("# DRAFT working copy\n"
               "# view preview: " + spec["view_name"] + "\n"
               + "".join(h + "\n" for h in header)
               + "".join(r + "\n" for r in rows))

    files = {
        "view-registration-request.json":
            json.dumps(request, indent=1, sort_keys=True) + "\n",
        "parameter-records.acl":
            "".join(l + "\n" for l in param_lines),
        "preview.txt": preview,
    }
    hashes = {}
    for fname, content in files.items():
        hashes[fname] = hashlib.sha256(content.encode()).hexdigest()

    handoff = {
        "status": "working copy",
        "route": "intake consumer",
        "files": hashes,
        "note": "Records are delivered to the consumer for appending parameters and registering the view."
    }
    files["delivery-handoff.json"] = (json.dumps(handoff, indent=1,
                                                  sort_keys=True) + "\n")
    hashes = {}
    for fname, content in files.items():
        with open(os.path.join(out_dir, fname), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(content)
        hashes[fname] = hashlib.sha256(content.encode()).hexdigest()
    return {"outcome": "BUILT", "scan": scan_result,
            "registrable": registrable, "entries": len(entries),
            "parameters": len(params), "out_dir": out_dir,
            "sha256": hashes}


def main():
    if len(sys.argv) < 2 or sys.argv[1] != "build":
        print(json.dumps(defect("usage: view_builder.py build "
                                "--spec SPEC --out-dir DIR")))
        return 1
    args = sys.argv[2:]
    opts = {}
    i = 0
    while i < len(args):
        if args[i].startswith("--") and i + 1 < len(args):
            opts[args[i][2:]] = args[i + 1]
            i += 2
        else:
            i += 1
    if "spec" not in opts or "out-dir" not in opts:
        print(json.dumps(defect("--spec and --out-dir are required")))
        return 1
    with open(opts["spec"], encoding="utf-8") as f:
        spec = json.load(f)
    if opts.get("view-index"):
        spec["view_index"] = opts["view-index"]
    result = build(spec, opts["out-dir"])
    try:
        log_line = {
            "ts": spec.get("ts"),
            "tool": "view-builder",
            "spec": os.path.basename(opts["spec"]),
            "view": spec.get("view_name"),
            "outcome": result.get("outcome"),
            "entries": result.get("entries"),
            "out_dir": opts["out-dir"],
            "sha256": (result.get("sha256") or {}).get(
                "delivery-handoff.json"),
        }
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "view-builder.log")
        with open(log_path, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(log_line, sort_keys=True) + "\n")
    except Exception:
        pass
    print(json.dumps(result, indent=1, sort_keys=True))
    if result["outcome"] == "REFUSED":
        return 1
    return 0 if result.get("registrable", True) else 3


if __name__ == "__main__":
    sys.exit(main())
