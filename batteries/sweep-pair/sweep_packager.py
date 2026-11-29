#!/usr/bin/env python3
"""Sweep packager (Tool Shop, personal-side).

Fetches the Gmail (label:agent-chatter) and Drive (AGENT-WORLD) deltas since
the stored watermarks and renders them as one packet file in the exact format
Grok accepted for SWEEP-001 (per-source sync headers, specified item fields
only, closed-set appendix present in every packet).

Transport only: this tool fetches and formats byte-faithfully. It makes no
judgments about items. Closure "intersections" in the appendix are literal
token matches against closures.txt, flagged for the reasoning seat to verify.

Usage: sweep_packager.py [--state state.json] [--out packets/]
Writes: packets/SWEEP-<NNN>-PACKETS.txt and packets/SWEEP-<NNN>-PACKETS.json
(the sidecar carries source_ids + watermarks for the runner's verification).
Does NOT advance state.json — the runner proposes, Phoenix commits.
"""
import argparse, base64, json, subprocess, sys, tempfile, os
from datetime import datetime, timezone

GWS = "/opt/hatch/bin/hatch_gws_cli"
AGENT_WORLD = "11cQyO62Mm_QwUC4XYpeslJH_S-pb5Q2E"
BODY_CAP = 20000  # raised from 2000 after SWEEP-002: the cap truncated an ARCH package mid-directive and the reasoning seat rightly refused to certify it. Correctness over packet size.
LIST_CAP = 100

def gws(args, params=None):
    cmd = [GWS] + args
    if params is not None:
        cmd += ["--params", json.dumps(params)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"gws {' '.join(args)} failed: {r.stderr[-300:]}")
    return json.loads(r.stdout)

def iso(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def decode_body(part):
    """First text/plain body in a Gmail payload tree, base64url-decoded."""
    if part.get("mimeType") == "text/plain":
        data = part.get("body", {}).get("data")
        if data:
            return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", "replace")
    for sp in part.get("parts", []):
        t = decode_body(sp)
        if t:
            return t
    return ""

def cap(text):
    text = text.strip()
    if len(text) > BODY_CAP:
        return text[:BODY_CAP] + f"\n[TRUNCATED by packager at {BODY_CAP} chars; full body {len(text)} chars]"
    return text

def fetch_gmail(wm_iso_str, sweep_id):
    wm_ms = int(datetime.strptime(wm_iso_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)
    listing = gws(["gmail", "users", "messages", "list"],
                  {"userId": "me", "q": "label:agent-chatter", "maxResults": LIST_CAP})
    msgs = listing.get("messages", [])
    items, hit_boundary = [], False
    for m in msgs:
        full = gws(["gmail", "users", "messages", "get"],
                   {"userId": "me", "id": m["id"], "format": "full"})
        ts = int(full["internalDate"])
        if ts <= wm_ms:
            hit_boundary = True
            break  # list is newest-first: everything after this is older than the watermark
        headers = {h["name"]: h["value"] for h in full.get("payload", {}).get("headers", [])}
        items.append({
            "source_id": full["id"],
            "thread_or_parent_id": full.get("threadId", ""),
            "timestamp": iso(ts),
            "from": headers.get("From", ""),
            "labels_or_path": "label:agent-chatter",
            "snippet_or_title": headers.get("Subject", full.get("snippet", "")[:120]),
            "body_or_text": cap(decode_body(full.get("payload", {}))),
        })
    items.sort(key=lambda x: x["timestamp"])
    truncated = not hit_boundary and len(msgs) >= LIST_CAP
    fetched = now_iso()
    wm_out = items[-1]["timestamp"] if items else fetched
    return items, wm_out, fetched, truncated

def fetch_drive(wm_iso_str):
    # Delta basis is modifiedTime, not createdTime: filings in AGENT-WORLD get
    # revised in place and renamed (read-markers), and those changes are state
    # the reasoning seat must see. A createdTime delta misses both.
    listing = gws(["drive", "files", "list"],
                  {"q": f"'{AGENT_WORLD}' in parents and modifiedTime > '{wm_iso_str}'",
                   "fields": "files(id,name,createdTime,modifiedTime,mimeType,size)",
                   "orderBy": "modifiedTime", "pageSize": LIST_CAP})
    files = listing.get("files", [])
    items = []
    for f in files:
        body = ""
        if f.get("mimeType") == "text/plain" and int(f.get("size", 0)) <= 262144:
            with tempfile.NamedTemporaryFile(delete=False) as tf:
                tmp = tf.name
            try:
                subprocess.run([GWS, "drive", "files", "get", "--params",
                                json.dumps({"fileId": f["id"], "alt": "media"}), "-o", tmp],
                               capture_output=True, text=True, timeout=120)
                with open(tmp, "rb") as fh:
                    body = cap(fh.read().decode("utf-8", "replace"))
            finally:
                os.unlink(tmp)
        if not body:
            body = f"(metadata only: {f.get('mimeType')}, {f.get('size', '?')} bytes)"
        items.append({
            "source_id": f["id"],
            "thread_or_parent_id": "AGENT-WORLD",
            "timestamp": f["modifiedTime"][:19] + "Z",
            "from": "drive-filing",
            "labels_or_path": f"AGENT-WORLD/{f['name']}",
            "snippet_or_title": f["name"],
            "body_or_text": body,
        })
    fetched = now_iso()
    wm_out = items[-1]["timestamp"] if items else wm_iso_str
    return items, wm_out, fetched, len(files) >= LIST_CAP

def appendix(items, closures):
    hits = []
    blob = " ".join((i["snippet_or_title"] + " " + i["body_or_text"]) for i in items)
    for line in closures:
        text, _, toks = line.partition(" | TOKENS: ")
        if any(t.strip() and t.strip() in blob for t in toks.split(",")):
            hits.append(f"POSSIBLE INTERSECTION (token match, verify): {text.strip()}")
    if not hits:
        return "EMPTY — no closure tokens match this delta (token check only; the accepted closure set in the work-order header governs)."
    return "\n".join(hits)

def render_packet(n, sweep_id, source, wm_in, wm_out, fetched, items, truncated, closures):
    hdr = (f"sync_header: {{sweep_id: {sweep_id}, source: {source}, watermark_in: {wm_in}, "
           f"watermark_out: {wm_out}, fetched_at: {fetched}, item_count: {len(items)}, "
           f"truncated: {str(truncated).lower()}, cami_fetch_id: tool-fetch-{sweep_id.lower()}-{source}}}")
    out = [f"=== PACKET {n} ===", hdr]
    if not items:
        out.append(f"items: NONE — the fetch covered the full span after the watermark and returned zero {source} items newer than the watermark.")
    else:
        out.append("items:")
        for i in items:
            out.append("- {" + ", ".join(f"{k}: {json.dumps(v) if k == 'body_or_text' else v}" for k, v in i.items()) + "}")
    out.append(f"closed_set_appendix: {appendix(items, closures)}")
    return "\n".join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "packets"))
    a = ap.parse_args()
    base = os.path.dirname(os.path.abspath(__file__))
    state = json.load(open(a.state))
    closures = [l.rstrip("\n") for l in open(os.path.join(base, "closures.txt")) if l.strip()]
    sweep_id = f"SWEEP-{state['sweep_seq'] + 1:03d}"
    g_items, g_out, g_fetched, g_trunc = fetch_gmail(state["gmail_watermark"], sweep_id)
    d_items, d_out, d_fetched, d_trunc = fetch_drive(state["drive_watermark"])
    text = (render_packet(1, sweep_id, "gmail", state["gmail_watermark"], g_out, g_fetched, g_items, g_trunc, closures)
            + "\n\n" + render_packet(2, sweep_id, "drive", state["drive_watermark"], d_out, d_fetched, d_items, d_trunc, closures) + "\n")
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"{sweep_id}-PACKETS.txt"), "w") as fh:
        fh.write(text)
    sidecar = {"sweep_id": sweep_id,
               "gmail": {"watermark_in": state["gmail_watermark"], "watermark_out": g_out,
                          "source_ids": [i["source_id"] for i in g_items], "truncated": g_trunc},
               "drive": {"watermark_in": state["drive_watermark"], "watermark_out": d_out,
                          "source_ids": [i["source_id"] for i in d_items], "truncated": d_trunc},
               "world_log_watermark": state["world_log_watermark"]}
    with open(os.path.join(a.out, f"{sweep_id}-PACKETS.json"), "w") as fh:
        json.dump(sidecar, fh, indent=2)
    print(f"{sweep_id}: gmail {len(g_items)} items (wm {state['gmail_watermark']} -> {g_out}), "
          f"drive {len(d_items)} items (wm {state['drive_watermark']} -> {d_out})")

if __name__ == "__main__":
    main()
