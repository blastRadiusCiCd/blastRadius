#!/usr/bin/env python3
"""Sweep runner (Tool Shop, personal-side).

Takes a packager output (packets/SWEEP-<NNN>-PACKETS.txt + .json sidecar),
builds the work-order call in the SWEEP-001-V2 format (work-order framing,
fresh chain — never a persona prompt), sends it to the Grok seat via the xai
helper, then mechanically verifies the report:
  - both packets' watermark_out values are echoed in the report text
  - every packet source_id appears in the report text (item accounting)
  - the report is non-empty
Writes the report + a verification file, proposes new watermarks to
state.proposed.json (Phoenix commits after double-check — probation rule),
and self-logs the call's cost to the spend ledger and the route log.

Usage:
  sweep_runner.py SWEEP-002            run + verify + propose
  sweep_runner.py SWEEP-002 --commit   advance state.json to the proposal
"""
import argparse, json, os, re, subprocess, sys

BASE = os.path.dirname(os.path.abspath(__file__))
XAI = os.path.expanduser("~/workspace/custom-connectors/custom.xai/bin/xai.py")
SPEND_LEDGER = os.path.expanduser("~/workspace/agent-system-notes/grok-seat/spend-ledger.tsv")
ROUTE_LOG = os.path.expanduser("~/workspace/agent-system-notes/route-log.tsv")
NOTES = {"SWEEP-002": "SWEEP 2 (second live sweep; Phoenix double-checks before any canon write. Sweep 1 was verified correct.)"}

def spend_cumulative():
    total = 0.0
    for line in open(SPEND_LEDGER):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 6:
            try:
                total += float(parts[5])
            except ValueError:
                pass
    return total

def next_route_id():
    mx = 0
    for line in open(ROUTE_LOG):
        m = re.match(r"G-(\d+)", line)
        if m:
            mx = max(mx, int(m.group(1)))
    return f"G-{mx + 1:03d}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep_id")
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    state_path = os.path.join(BASE, "state.json")
    proposed_path = os.path.join(BASE, "state.proposed.json")

    if a.commit:
        prop = json.load(open(proposed_path))
        state = json.load(open(state_path))
        assert prop["sweep_id"] == a.sweep_id, "proposal is for a different sweep"
        state["gmail_watermark"] = prop["gmail_watermark"]
        state["drive_watermark"] = prop["drive_watermark"]
        state["sweep_seq"] = int(a.sweep_id.split("-")[1])
        json.dump(state, open(state_path, "w"), indent=2)
        print(f"committed: gmail -> {state['gmail_watermark']}, drive -> {state['drive_watermark']}, seq {state['sweep_seq']}")
        return

    sidecar = json.load(open(os.path.join(BASE, "packets", f"{a.sweep_id}-PACKETS.json")))
    packets = open(os.path.join(BASE, "packets", f"{a.sweep_id}-PACKETS.txt")).read()
    closures = "; ".join(l.split(" | TOKENS:")[0].strip()
                         for l in open(os.path.join(BASE, "closures.txt")) if l.strip())
    spend = spend_cumulative()
    prompt = (open(os.path.join(BASE, "template.txt")).read()
              .replace("{SWEEP_ID}", a.sweep_id)
              .replace("{GMAIL_WM}", sidecar["gmail"]["watermark_in"])
              .replace("{DRIVE_WM}", sidecar["drive"]["watermark_in"])
              .replace("{WORLD_LOG_WM}", sidecar["world_log_watermark"])
              .replace("{CLOSURES}", closures)
              .replace("{SPEND}", f"{spend:.2f}")
              .replace("{SWEEP_NOTE}", NOTES.get(a.sweep_id, f"{a.sweep_id} (live sweep; Phoenix double-checks before any canon write.)"))
              + "\n" + packets)
    prompt_path = os.path.join(BASE, "reports", f"{a.sweep_id}-PROMPT.txt")
    with open(prompt_path, "w") as fh:
        fh.write(prompt)
    r = subprocess.run([sys.executable, XAI, "respond", "--model", "grok-4.7",
                        "--input-file", prompt_path],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(f"xai call failed: {r.stderr[-400:]}")
        sys.exit(1)
    resp = json.loads(r.stdout)
    text = resp.get("text", "")
    usage = resp.get("usage", {})
    ticks = usage.get("cost_in_usd_ticks")
    cost = ticks / 1e10 if ticks else None

    report_path = os.path.join(BASE, "reports", f"{a.sweep_id}-REPORT.md")
    with open(report_path, "w") as fh:
        fh.write(text)

    checks = {}
    checks["report_nonempty"] = len(text.strip()) > 0
    checks["gmail_watermark_echoed"] = sidecar["gmail"]["watermark_out"] in text
    checks["drive_watermark_echoed"] = sidecar["drive"]["watermark_out"] in text
    all_ids = sidecar["gmail"]["source_ids"] + sidecar["drive"]["source_ids"]
    missing = [i for i in all_ids if i not in text]
    checks["all_items_accounted"] = not missing
    ver = {"sweep_id": a.sweep_id, "response_id": resp.get("id"), "cost_usd": cost,
           "checks": checks, "missing_source_ids": missing,
           "verified": all(checks.values())}
    with open(os.path.join(BASE, "reports", f"{a.sweep_id}-VERIFICATION.json"), "w") as fh:
        json.dump(ver, fh, indent=2)
    json.dump({"sweep_id": a.sweep_id,
               "gmail_watermark": sidecar["gmail"]["watermark_out"],
               "drive_watermark": sidecar["drive"]["watermark_out"]},
              open(proposed_path, "w"), indent=2)

    if cost is not None:
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        with open(SPEND_LEDGER, "a") as fh:
            fh.write(f"{today}\t{resp.get('id')}\tsweep-runner {a.sweep_id}\t{usage.get('input_tokens')}\t{usage.get('output_tokens')}\t{cost:.4f}\tsweep pair tool, fresh chain\n")
        with open(ROUTE_LOG, "a") as fh:
            fh.write(f"{next_route_id()}\t{today}\tsweep\tgrok\t{a.sweep_id} via sweep pair\t-\t{usage.get('input_tokens')}\t{usage.get('output_tokens')}\t{cost:.4f}\t{usage.get('cached_tokens', 0)}\t{'pass' if ver['verified'] else 'fail'}\t-\n")
    print(json.dumps(ver, indent=2))

if __name__ == "__main__":
    main()
