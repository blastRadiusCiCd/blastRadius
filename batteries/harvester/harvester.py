#!/usr/bin/env python3
"""Architecture harvester (Tool Shop, personal-side; channel build item 0).

Pulls the current architecture pieces — the full AGENT-WORLD Drive folder and
the local canon registers — into one pinned snapshot: every piece stored with
its SHA-256, and every text piece section-indexed (heading-level sections,
each with its own hash, per the Spec Index design). The channel tools consume
this snapshot instead of hand-fetched state, and later harvests diff against
it section by section (NEW / CHANGED / UNCHANGED).

Usage: harvester.py [--out snapshots/]
Writes: snapshots/<timestamp>/pieces/... and snapshots/<timestamp>/MANIFEST.json
"""
import argparse, hashlib, json, os, re, subprocess, sys, unicodedata
from datetime import datetime, timezone

GWS = "/opt/hatch/bin/hatch_gws_cli"
AGENT_WORLD = "11cQyO62Mm_QwUC4XYpeslJH_S-pb5Q2E"
BASE = os.path.dirname(os.path.abspath(__file__))
NOTES = os.path.expanduser("~/workspace/agent-system-notes")

# Local canon registers + living documents (Spec Index design, initial set).
LOCAL_PIECES = [
    "pool-queue-log.md",
    "LOGGING-AND-TUNING.md",
    "route-log.tsv",
    "PF5-SPEC.txt",
    "RETURN-STATUS-SPEC.txt",
    "ARCH-000067-PACKAGE.txt",
    "grok-seat/GROK-SEAT-SPEC-DRAFT.txt",
    "grok-seat/TOKEN-WEIGHT-SYSTEM-DRAFT.md",
    "grok-seat/SWEEP-PACKET-HEADER.md",
    "grok-seat/spend-ledger.tsv",
    "grok-seat/SPEC-INDEX-DESIGN.md",
    "grok-seat/THROUGHPUT-CHANNEL-PLAN.md",
    "grok-seat/PARALLEL-BUILD-DELIBERATION.md",
    "~/workspace/toolshop/sweep-pair/closures.txt",
    "~/workspace/toolshop/sweep-pair/state.json",
    "~/workspace/your_files/CURRENT-CONSTRUCTION-ORDER.md",
]

def gws_json(args, params=None):
    cmd = [GWS] + args
    if params is not None:
        cmd += ["--params", json.dumps(params)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"gws {' '.join(args)} failed: {r.stderr[-200:]}")
    return json.loads(r.stdout)

def gws_download(file_id, out_path, export_mime=None):
    if export_mime:
        cmd = [GWS, "drive", "files", "export", "--params",
               json.dumps({"fileId": file_id, "mimeType": export_mime}), "-o", out_path]
    else:
        cmd = [GWS, "drive", "files", "get", "--params",
               json.dumps({"fileId": file_id, "alt": "media"}), "-o", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return r.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0

def canonical(text):
    return unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))

def sha(b):
    return hashlib.sha256(b).hexdigest()

HEADING = re.compile(r"^(#{1,4}\s+.+|[A-Z][A-Z0-9 /&'\-]{4,}:?\s*)$")

def section_index(text):
    """Split on heading lines; return [{id, sha256, chars}] in order."""
    lines = canonical(text).split("\n")
    sections, cur_id, cur = [], "PREAMBLE", []
    def flush():
        if cur:
            body = "\n".join(cur)
            sections.append({"id": cur_id, "sha256": sha(body.encode("utf-8")), "chars": len(body)})
    for ln in lines:
        if HEADING.match(ln.strip()) and len(ln.strip()) > 4:
            flush()
            cur_id, cur = ln.strip().lstrip("# ").rstrip(":")[:80], [ln]
        else:
            cur.append(ln)
    flush()
    return sections

def safe_name(name, fid):
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:100]
    return f"{fid[:8]}__{s}" if fid else s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(BASE, "snapshots"))
    a = ap.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
    snap = os.path.join(a.out, stamp)
    pieces_dir = os.path.join(snap, "pieces")
    os.makedirs(pieces_dir, exist_ok=True)
    manifest = {"snapshot_id": stamp, "harvested_at": datetime.now(timezone.utc).isoformat(),
                "agent_world_folder": AGENT_WORLD, "pieces": []}

    # --- Drive: full AGENT-WORLD pull ---
    listing, token = [], None
    while True:
        params = {"q": f"'{AGENT_WORLD}' in parents", "fields": "files(id,name,mimeType,size,createdTime,modifiedTime),nextPageToken",
                  "pageSize": 100, "orderBy": "name"}
        if token:
            params["pageToken"] = token
        d = gws_json(["drive", "files", "list"], params)
        listing += d.get("files", [])
        token = d.get("nextPageToken")
        if not token:
            break
    for f in listing:
        entry = {"name": f["name"], "source": f"drive:{f['id']}", "mime": f.get("mimeType"),
                 "size": int(f.get("size", 0)) if f.get("size") else None,
                 "modified": f.get("modifiedTime"), "sha256": None, "sections": None, "note": ""}
        mime = f.get("mimeType", "")
        target = os.path.join(pieces_dir, safe_name(f["name"], f["id"]))
        ok = False
        if mime == "text/plain":
            ok = gws_download(f["id"], target)
        elif mime == "application/vnd.google-apps.document":
            ok = gws_download(f["id"], target, "text/plain")
        elif mime == "application/vnd.google-apps.spreadsheet":
            ok = gws_download(f["id"], target, "text/csv")
        else:
            entry["note"] = "metadata only (mime not harvested as text)"
        if ok:
            data = open(target, "rb").read()
            entry["sha256"] = sha(data)
            try:
                entry["sections"] = section_index(data.decode("utf-8"))
            except UnicodeDecodeError:
                entry["note"] = "binary content; no section index"
        elif not entry["note"]:
            entry["note"] = "download failed"
        manifest["pieces"].append(entry)

    # --- Local canon pieces ---
    local_dir = os.path.join(pieces_dir, "local")
    os.makedirs(local_dir, exist_ok=True)
    for rel in LOCAL_PIECES:
        path = os.path.expanduser(rel) if rel.startswith("~") else os.path.join(NOTES, rel)
        entry = {"name": os.path.basename(path), "source": f"local:{path}", "mime": "text/plain",
                 "size": None, "modified": None, "sha256": None, "sections": None, "note": ""}
        if not os.path.exists(path):
            entry["note"] = "MISSING at harvest time"
            manifest["pieces"].append(entry)
            continue
        data = open(path, "rb").read()
        entry["size"] = len(data)
        entry["modified"] = datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).isoformat()
        entry["sha256"] = sha(data)
        with open(os.path.join(local_dir, safe_name(os.path.basename(path), None)), "wb") as fh:
            fh.write(data)
        try:
            entry["sections"] = section_index(data.decode("utf-8"))
        except UnicodeDecodeError:
            entry["note"] = "binary content; no section index"
        manifest["pieces"].append(entry)

    with open(os.path.join(snap, "MANIFEST.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)
    hashed = sum(1 for p in manifest["pieces"] if p["sha256"])
    print(f"snapshot {stamp}: {len(manifest['pieces'])} pieces, {hashed} hashed, "
          f"{sum(1 for p in manifest['pieces'] if p['sections'])} section-indexed -> {snap}")

if __name__ == "__main__":
    main()
