#!/usr/bin/env python3
"""friction_pass.py - one pass over the operator-side logs extracting
candidate friction flags for the proposal system.

Fixed per the 2026-11-28 oversight review (PASS-WITH-FIXES):
- ONE taxonomy of six first-class classes (F1-F6, see TAXONOMY).
  The two classes the live pass emitted beyond the original four
  (operator_monitoring_duty, operator_correction) are first-class
  classes F5 and F6, not ad-hoc labels.
- Recurrence counts DEDUPED EVENTS, not labels. A deduped event is
  one normalized signature: (time window + actor + class), where the
  time window is the event's calendar day, the actor is the operator,
  and the class is the taxonomy signal. Multiple source lines, files,
  or charters citing the same signature are citations of ONE event:
  they raise its citation_count, never its recurrence.
- Scoring uses the OPEN WINDOW: deduped events since the mechanism
  was last synthesized, shipped, or dropped. Lifetime counts may be
  displayed but are never scored (see window_recurrence in the
  proposal records and is_suppressed / reproposal_allowed below).
- A dropped proposal suppresses re-proposal of its mechanism until a
  new in-window deduped event arrives or the operator reopens it.
- A work-system path as an input source is REJECTED, not parsed:
  the pass reports it, contributes no flags from it, and exits 2.

This tool PROPOSES flags for a reviewer to confirm; it does not
assert them. Append-only for flags: a signature already in the
output is skipped (its citations are already on record).

Stdlib only. Usage:
  friction_pass.py [--sources FILE ...] [--out FILE] [--dry-run]
Defaults: the standing source list below; out =
agent-system-notes/proposals/friction-flags.jsonl.
A missing source file is skipped with a note on stderr, never fatal.
A work-system source is rejected (exit 2), never parsed.
"""
import argparse
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
DEFAULT_SOURCES = [
    os.path.join(HOME, "workspace/agent-system-notes/phoenix-defect-log.md"),
    os.path.join(HOME, "workspace/agent-system-notes/kick-log.md"),
    os.path.join(HOME, "workspace/agent-system-notes/warp-sentinel-log.md"),
    os.path.join(HOME, "MEMORY.md"),
]
DEFAULT_OUT = os.path.join(
    HOME, "workspace/agent-system-notes/proposals/friction-flags.jsonl")
DEFAULT_PROPOSALS = os.path.join(
    HOME, "workspace/agent-system-notes/proposals/proposals.jsonl")

ACTOR = "operator"

# The single taxonomy. Design doc section 1 uses exactly these six.
TAXONOMY = {
    "F1": "operator_originated_mechanism",
    "F2": "repeated_instruction",
    "F3": "idle_capacity_notice",
    "F4": "workaround_invention",
    "F5": "operator_monitoring_duty",
    "F6": "operator_correction",
}
SIGNAL_TO_CLASS = {v: k for k, v in TAXONOMY.items()}

# signal name -> (regex, mechanism hint). Patterns are deliberately
# narrow: they fire on the recorded language of operator friction.
SIGNALS = [
    ("operator_originated_mechanism", re.compile(
        r"(Robb|operator).{0,60}originated|originated (it|the|a) |"
        r"he originated", re.I),
     "a standing board/registry the system maintains before the gap appears"),
    ("repeated_instruction", re.compile(
        r"said this so many times|re-?stated|repeatedly|repeating an "
        r"instruction|stated repeatedly|had to (say|state|repeat)", re.I),
     "capture the instruction once as a standing rule with a mechanical gate"),
    ("idle_capacity_notice", re.compile(
        r"IDLE-WHILE-WAITING|idle capacity|idle while|noticing idle|"
        r"that'?s idle|utilization was low", re.I),
     "an always-on utilization sentinel that acts before the operator notices"),
    ("workaround_invention", re.compile(
        r"workaround|hand-invent|inventing a|one-word|shorthand", re.I),
     "a named, filed procedure so the shorthand exists before the incident"),
    ("operator_monitoring_duty", re.compile(
        r"watch it|watch the|monitoring duty|You need to watch", re.I),
     "the system watches its own queues and reports outcomes, not duties"),
    ("operator_correction", re.compile(
        r"Robb: \"|caught by Robb|Robb caught|corrected by Robb", re.I),
     "a pre-flight check that catches the class before the operator does"),
]

DATE_RE = re.compile(r"(20\d\d-\d\d-\d\d)")
HEADING_DATE_RE = re.compile(r"^#{1,4}\s+(20\d\d-\d\d-\d\d)")

# Work-system source markers: any input path carrying one of these is
# rejected outright. Operator-side sources live in the coordinator's
# own notes/logs and never carry these markers.
WORK_SYSTEM_MARKERS = [
    re.compile(r"^[a-zA-Z]:[\\/]"),                 # windows drive path
    re.compile(r"rsutter1|sgs-reporting|sgs_report", re.I),
    re.compile(r"project-intelligence|conveyor", re.I),
    re.compile(r"optum\.com|work[-_ ]system|work[-_ ]laptop", re.I),
    re.compile(r"(^|[/\\])work-system([/\\]|$)", re.I),
]


def is_work_system_path(path):
    return any(p.search(path) for p in WORK_SYSTEM_MARKERS)


def dedup_signature(ts, actor, signal):
    """Normalized dedup signature: time window + actor + class.
    The time window is the event's calendar day (ts date)."""
    window = (ts or "")[:10]
    return f"{window}|{actor}|{signal}"


def slug(text):
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return text[:60] or "friction"


def extract(path):
    """Yield raw candidate hits (one per matching line) from a file.
    Aggregation into deduped events happens in aggregate()."""
    hits = []
    current_date = None
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    base = os.path.basename(path)
    for raw in lines:
        line = raw.strip()
        m = HEADING_DATE_RE.match(line)
        if m:
            current_date = m.group(1)
        if not line:
            continue
        dm = DATE_RE.search(line)
        if dm:
            current_date = dm.group(1)
        date = current_date
        if date is None:
            continue  # no citation date available: not a usable flag
        for signal, pat, hint in SIGNALS:
            if pat.search(line):
                quote = line[:160]
                hits.append({
                    "ts": date,
                    "source": base,
                    "source_path": path,
                    "signal": signal,
                    "friction": quote,
                    "operator_action": signal.replace("_", " "),
                    "mechanism_that_would_have_prevented_it": hint,
                    "quote": quote,
                })
                break  # one hit per line: first matching signal wins
    return hits


def aggregate(hits):
    """Collapse raw hits into deduped events by normalized signature.
    Extra hits for a signature become citations, not new events."""
    events = {}
    order = []
    for hit in hits:
        sig = dedup_signature(hit["ts"], ACTOR, hit["signal"])
        if sig not in events:
            ev = dict(hit)
            ev["actor"] = ACTOR
            ev["window"] = hit["ts"][:10]
            ev["class"] = SIGNAL_TO_CLASS[hit["signal"]]
            ev["dedup_signature"] = sig
            ev["friction_key"] = sig
            ev["citation_count"] = 0
            ev["citations"] = []
            ev["recurrence_count"] = 1  # one deduped event
            ev["status"] = "candidate - reviewer to confirm"
            events[sig] = ev
            order.append(sig)
        ev = events[sig]
        ev["citation_count"] += 1
        ev["citations"].append(
            {"source": hit["source"], "ts": hit["ts"],
             "quote": hit["quote"]})
    return [events[s] for s in order]


def class_window_counts(flags):
    """Deduped-event count per signal in the given flag set.
    This - never a label count - is the scoring recurrence."""
    counts = {}
    seen = set()
    for f in flags:
        sig = f.get("dedup_signature") or dedup_signature(
            f.get("ts", ""), f.get("actor", ACTOR), f.get("signal", ""))
        if sig in seen:
            continue
        seen.add(sig)
        counts[f["signal"]] = counts.get(f["signal"], 0) + 1
    return counts


def is_suppressed(proposal, window_counts):
    """Drop suppression: a dropped proposal suppresses re-proposal of
    its mechanism until a NEW in-window deduped event for its class
    arrives (window count above the count recorded at drop time) or
    the operator reopens it."""
    if proposal.get("status") != "dropped":
        return False
    if proposal.get("reopened_by_operator"):
        return False
    signal = proposal.get("signal") or proposal.get("friction_class_signal")
    if not signal:
        return True  # dropped, no class on record: stays suppressed
    at_drop = proposal.get("window_event_count_at_drop", 0)
    return window_counts.get(signal, 0) <= at_drop


def reproposal_allowed(proposal, window_counts):
    return not is_suppressed(proposal, window_counts)


def load_existing(out_path):
    records, sigs = [], set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                records.append(rec)
                sigs.add(rec.get("dedup_signature") or dedup_signature(
                    rec.get("ts", ""), rec.get("actor", ACTOR),
                    rec.get("signal", "")))
    return records, sigs


def next_flag_id(records):
    n = 0
    for r in records:
        m = re.match(r"FLAG-(\d+)$", r.get("id", "") or "")
        if m:
            n = max(n, int(m.group(1)))
    return n + 1


def run(sources, out_path, dry_run=False):
    """Returns (new_flags, rejected_paths)."""
    rejected = []
    hits = []
    for path in sources:
        if is_work_system_path(path):
            print(f"REJECTED: work-system source, not parsed: {path}",
                  file=sys.stderr)
            rejected.append(path)
            continue
        if not os.path.exists(path):
            print(f"NOTE: source absent, skipped: {path}", file=sys.stderr)
            continue
        hits.extend(extract(path))
    existing, existing_sigs = load_existing(out_path)
    new_flags = []
    nid = next_flag_id(existing)
    for ev in aggregate(hits):
        if ev["dedup_signature"] in existing_sigs:
            continue
        existing_sigs.add(ev["dedup_signature"])
        ev["id"] = f"FLAG-{nid:03d}"
        nid += 1
        new_flags.append(ev)
    if new_flags and not dry_run:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "a", encoding="utf-8") as f:
            for flag in new_flags:
                f.write(json.dumps(flag, ensure_ascii=False) + "\n")
    return new_flags, rejected


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", nargs="*", default=DEFAULT_SOURCES)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    new, rejected = run(args.sources, args.out, dry_run=args.dry_run)
    print(f"friction_pass: {len(new)} new candidate flag(s)"
          + (" (dry run, nothing written)" if args.dry_run else
             f" appended to {args.out}"))
    if rejected:
        print(f"friction_pass: {len(rejected)} work-system source(s) "
              f"REJECTED, not parsed", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
