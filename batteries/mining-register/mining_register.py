#!/usr/bin/env python3
"""Mining-track register — Imperatives Row 6 build.

One row per mining track: description, start, end, finds, value
score, reason for stop. Live and closed tracks both appear.

Rules enforced by this tool (Row 6 acceptance criteria):
  - A track cannot start without a row: `add` creates the row
    atomically (temp file + rename for both the JSON source and
    the rendered Markdown) in the same operation that registers
    the track.
  - End date is set only when a track is stopped.
  - Closing a track REQUIRES a stop reason; the close operation
    refuses without one.
  - Live tracks carry end = "none" and stop_reason = "none".
  - Finds / value scores come from evidence or are marked
    UNOBSERVED — never invented.

Storage:
  <base>/MINING-REGISTER.json  machine-readable source
  <base>/MINING-REGISTER.md    rendered view (regenerated on write)
Default base: ~/workspace/agent-system-notes/imperatives/
Override with --base-dir (used by the battery's sandbox tests).
"""
import argparse
import json
import pathlib
import sys
import tempfile

DEFAULT_BASE = pathlib.Path.home() / "workspace" / "agent-system-notes" / "imperatives"
FIELDS = ["track", "description", "start", "end", "finds",
          "value_score", "stop_reason", "status", "evidence_source"]
NONE = "none"
UNOBSERVED = "UNOBSERVED"

# Seed census built 2026-11-28 from live evidence in
# agent-system-notes (night-hammer-log.md, evaluator-log.md,
# VALUE-POINTS.md, timer units, distillate documents) and the
# Row 6 evidence text in toolshop/imperatives-sync/state.json.
SEED_TRACKS = [
    {
        "track": "night-hammer",
        "description": "Chaos + mining hammer on a 15-minute systemd timer: kick scoring, spend drawdown, meter report, pen age/runway probes, fingerprint scan over drafts, backlog and router census; appends one block per run to its log and FLAGs failures.",
        "start": "2026-11-28 02:18 CST",
        "end": NONE,
        "finds": "Log blocks recorded in agent-system-notes/night-hammer-log.md (6 blocks on file at register build); recurring finds include pen-return ages (20 filed / 10 returned, median latency 1.1h at first run), backlog and router censuses, fingerprint scan 0 HARD mentions over drafts.",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/night_hammer.py; agent-system-notes/night-hammer-log.md; agent-system-notes/kick-watch-units/night-hammer.timer (15 min)",
    },
    {
        "track": "evaluator",
        "description": "Continuous scoring stream on a 5-minute systemd timer: kick scores against the 100% bar, stall-log census by class, router census; computes a value signature per run and recommends (never executes) a stop after 12 consecutive zero-value runs.",
        "start": "2026-11-28 02:50 CST",
        "end": NONE,
        "finds": "Log blocks recorded in agent-system-notes/evaluator-log.md (14 blocks on file at register build); stall census at last recorded blocks: BASH-STOP=1, CLI-DROP EXECUTED=1; router census done=5, open=16; zero-value streak 0.",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/evaluator.py; agent-system-notes/evaluator-log.md; agent-system-notes/kick-watch-units/evaluator.timer (5 min)",
    },
    {
        "track": "pen-ager",
        "description": "Value-round miner (rank 1): mines the phone-side pen watch state for return age per filed package — filed / answered / returned three-state, return latency; wired into the night hammer. Own-channel records only.",
        "start": "2026-11-28 03:00 CST",
        "end": NONE,
        "finds": "First run: 20 filed, 10 returned, median return latency 1.1h; unreturned packages identified with ages (2.3-3.0h for the then-live set at first run).",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/pen_ager.py; agent-system-notes/VALUE-POINTS.md row 1; pool-queue-log.md 2026-11-28 03:00 CST entry",
    },
    {
        "track": "runway",
        "description": "Value-round miner (rank 9): cap runway in hours at current burn rate for the metered seats, computed from phone-side ledgers and owner-reported meter readings only; wired into the night hammer.",
        "start": "2026-11-28 03:00 CST",
        "end": NONE,
        "finds": "First run: $603 left at $6.34/hr = 95h to the $1,000 cap on the work-executor meter; $25.77 left of the $30 ceiling on the design-seat ledger (figures as of 2026-11-28 03:00 CST).",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/runway.py; agent-system-notes/VALUE-POINTS.md row 9",
    },
    {
        "track": "node-bus-miner",
        "description": "Value-round miner (rank 2) built into the node hammer on the laptop node: bus events.log class census (reclaim / dead-letter loops), FLAG on any id claimed 3+ times in the window.",
        "start": "2026-11-28 03:00 CST",
        "end": NONE,
        "finds": "Miner armed and live in the node hammer at build; events.log empty at first read (handler writes on claim), so no reclaim-loop finds recorded yet — signal lands when the bus works.",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/VALUE-POINTS.md row 2; pool-queue-log.md 2026-11-28 02:49 and 03:00 CST entries (node hammer deployed, service verified active)",
    },
    {
        "track": "node-vitals-slope",
        "description": "Value-round miner (rank 7) built into the node hammer on the laptop node: memory-available drift (slope) across the node vitals log each cycle.",
        "start": "2026-11-28 03:00 CST",
        "end": NONE,
        "finds": "First read: mem_avail 9.1 -> 9.2 GB across 3 samples, flat.",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/VALUE-POINTS.md row 7",
    },
    {
        "track": "bash-component-mining",
        "description": "Mining track directed 2026-11-25: cluster the work executor's recurring bash sequences by signature from battery-log MECHANISM / TOKEN_ESTIMATE_BRACKET fields; recurring sequences promote into a named, parameterized, hash-pinned component library executed by a runner.",
        "start": "2026-11-25",
        "end": NONE,
        "finds": UNOBSERVED + " — direction document on file; no mining finds recorded in the sources probed at register build",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/FOR-LEX__REX-BASH-COMPONENTS__2026-11-25.md (direction, 2026-11-25); Imperatives state.json row 6 E (directed 2026-11-25)",
    },
    {
        "track": "video-distillate-mining",
        "description": "Mining track from 2026-11-25: read external video transcripts once and distill them against standing doctrine into adoption / rejection notes for the agent system.",
        "start": "2026-11-25",
        "end": NONE,
        "finds": "Distillate documents on file: VIDEO-DISTILLATE-FACTORY-2026-11-25.md, VIDEO-DISTILLATE-HARNESS-2026-11-25.md, VIDEO-DISTILLATE-SKILLS-2026-11-25.md, plus distillate argument / idea-bank notes dated 2026-11-25 (adoptions incl. worktree isolation for parallel lanes, approver calibration, explicit round caps).",
        "value_score": UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": "agent-system-notes/VIDEO-DISTILLATE-*.md (2026-11-25); Imperatives state.json row 6 E (2026-11-25)",
    },
    {
        "track": "executor-usage-mining",
        "description": "Proposed mining of work-side executor usage files (session logs / usage parsers over files on the work machine) to meter executor spend.",
        "start": UNOBSERVED + " — start not recorded in the sources probed; track closed before a register existed",
        "end": "2026-11-28 02:55 CST",
        "finds": "none — closed on scope grounds before mining ran; owner metering from owner-reported readings only is the standing replacement.",
        "value_score": UNOBSERVED,
        "stop_reason": "Mining the work system is banned; owner metering only (scope boundary set 2026-11-28 02:55 CST — mining covers own systems only).",
        "status": "closed",
        "evidence_source": "agent-system-notes/VALUE-POINTS.md scope boundary (2026-11-28 02:55 CST); Imperatives state.json row 6 E",
    },
]


def paths(base):
    base = pathlib.Path(base)
    return base / "MINING-REGISTER.json", base / "MINING-REGISTER.md"


def validate_row(row):
    errs = []
    for f in FIELDS:
        if f not in row or str(row[f]).strip() == "":
            errs.append(f"{row.get('track','?')}: field '{f}' missing/empty")
    if row.get("status") not in ("live", "closed"):
        errs.append(f"{row.get('track','?')}: status must be live|closed")
    if row.get("status") == "live":
        if row.get("end") != NONE:
            errs.append(f"{row['track']}: live track must have end=none")
        if row.get("stop_reason") != NONE:
            errs.append(f"{row['track']}: live track must have stop_reason=none")
    if row.get("status") == "closed":
        if not row.get("end") or row["end"] == NONE:
            errs.append(f"{row['track']}: closed track must have an end date")
        if not row.get("stop_reason") or row["stop_reason"] == NONE:
            errs.append(f"{row['track']}: closed track must have a stop reason")
    return errs


def load(base):
    jpath, _ = paths(base)
    if not jpath.exists():
        return []
    return json.loads(jpath.read_text())["tracks"]


def render_md(tracks):
    live = sum(1 for t in tracks if t["status"] == "live")
    closed = sum(1 for t in tracks if t["status"] == "closed")
    lines = [
        "# Mining-Track Register — Imperatives Row 6",
        "",
        "One row per mining track. Live and closed tracks both appear.",
        "Maintained by toolshop/mining-register/mining_register.py — "
        "edit via the tool (add / close), not by hand.",
        "",
        f"Tracks: {len(tracks)} total — {live} live, {closed} closed.",
        "",
        "| track | description | start | end | finds | value score | reason for stop | status | evidence source |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    def esc(s):
        return str(s).replace("|", "\\|").replace("\n", " ")
    for t in tracks:
        lines.append("| " + " | ".join(esc(t[f]) for f in FIELDS) + " |")
    lines.append("")
    return "\n".join(lines)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with open(fd, "w") as f:
            f.write(text)
        pathlib.Path(tmp).replace(path)
    except BaseException:
        pathlib.Path(tmp).unlink(missing_ok=True)
        raise


def save(base, tracks):
    errs = []
    seen = set()
    for t in tracks:
        if t["track"] in seen:
            errs.append(f"duplicate track: {t['track']}")
        seen.add(t["track"])
        errs.extend(validate_row(t))
    if errs:
        raise SystemExit("REFUSED — register would be invalid:\n- " + "\n- ".join(errs))
    jpath, mpath = paths(base)
    atomic_write(jpath, json.dumps({"tracks": tracks}, indent=2) + "\n")
    atomic_write(mpath, render_md(tracks))


def cmd_init(base):
    jpath, _ = paths(base)
    if jpath.exists():
        print(f"register already exists at {jpath} — not overwritten")
        return 0
    save(base, [dict(t) for t in SEED_TRACKS])
    print(f"seeded {len(SEED_TRACKS)} tracks -> {jpath}")
    return 0


def cmd_list(base):
    tracks = load(base)
    if not tracks:
        print("register empty / not seeded — run: mining_register.py init")
        return 0
    live = [t for t in tracks if t["status"] == "live"]
    closed = [t for t in tracks if t["status"] == "closed"]
    for t in tracks:
        print(f"{t['track']:<24} {t['status']:<7} start={t['start']}  end={t['end']}  value={t['value_score']}")
    print(f"\n{len(tracks)} tracks: {len(live)} live, {len(closed)} closed")
    return 0


def cmd_add(base, args):
    tracks = load(base)
    if any(t["track"] == args.track for t in tracks):
        print(f"REFUSED — track '{args.track}' already has a row", file=sys.stderr)
        return 1
    row = {
        "track": args.track,
        "description": args.description,
        "start": args.start,
        "end": NONE,
        "finds": args.finds or UNOBSERVED,
        "value_score": args.value_score or UNOBSERVED,
        "stop_reason": NONE,
        "status": "live",
        "evidence_source": args.evidence or UNOBSERVED,
    }
    tracks.append(row)
    save(base, tracks)  # atomic: row exists in the same write that registers the track
    print(f"added live track '{args.track}' (row created atomically)")
    return 0


def cmd_score(base, args):
    """Write a verified value score (Grok G2 scoring pass, 2026-11-28).

    The register schema has exactly nine columns, so the basis rides
    inside value_score as the canonical basis string, which begins
    with the score itself ("1, finds used; no decision changed").
    Band-match is enforced: the basis must open with "<score>,".
    A scored track cannot be re-scored through this command — a
    changed score is a new governance act, not an edit."""
    if args.score not in (0, 1, 2, 3):
        print(f"REFUSED — score must be in {{0,1,2,3}}, got {args.score}", file=sys.stderr)
        return 1
    basis = (args.basis or "").strip()
    if not basis.startswith(f"{args.score},"):
        print(f"REFUSED — basis must be the canonical band string opening "
              f"with '{args.score},' (got {basis!r})", file=sys.stderr)
        return 1
    tracks = load(base)
    for t in tracks:
        if t["track"] == args.track:
            if t["value_score"] != UNOBSERVED:
                print(f"REFUSED — track '{args.track}' already scored "
                      f"({t['value_score']!r}); re-scoring is a new governance act",
                      file=sys.stderr)
                return 1
            t["value_score"] = basis
            save(base, tracks)
            print(f"scored track '{args.track}' -> {basis}")
            return 0
    print(f"REFUSED — no such track '{args.track}'", file=sys.stderr)
    return 1


def cmd_close(base, args):
    if not args.reason or not args.reason.strip():
        print("REFUSED — closing a track requires --reason (reason for stop)", file=sys.stderr)
        return 1
    if not args.end or not args.end.strip():
        print("REFUSED — closing a track requires --end (end date)", file=sys.stderr)
        return 1
    tracks = load(base)
    for t in tracks:
        if t["track"] == args.track:
            if t["status"] == "closed":
                print(f"REFUSED — track '{args.track}' is already closed", file=sys.stderr)
                return 1
            t["status"] = "closed"
            t["end"] = args.end
            t["stop_reason"] = args.reason
            save(base, tracks)
            print(f"closed track '{args.track}' end={args.end}")
            return 0
    print(f"REFUSED — no such track '{args.track}'", file=sys.stderr)
    return 1


def main():
    p = argparse.ArgumentParser(description="Mining-track register (Imperatives Row 6)")
    p.add_argument("--base-dir", default=str(DEFAULT_BASE))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="seed the register from the built-in evidence census")
    sub.add_parser("list", help="list tracks and the live/closed split")
    a = sub.add_parser("add", help="add a live track (creates its row atomically)")
    a.add_argument("--track", required=True)
    a.add_argument("--description", required=True)
    a.add_argument("--start", required=True)
    a.add_argument("--finds")
    a.add_argument("--value-score")
    a.add_argument("--evidence")
    c = sub.add_parser("close", help="close a track (stop reason required)")
    c.add_argument("--track", required=True)
    c.add_argument("--end", required=True)
    c.add_argument("--reason", required=True)
    s = sub.add_parser("score", help="write a verified value score (canonical basis string)")
    s.add_argument("--track", required=True)
    s.add_argument("--score", required=True, type=int)
    s.add_argument("--basis", required=True)
    args = p.parse_args()
    if args.cmd == "init":
        return cmd_init(args.base_dir)
    if args.cmd == "list":
        return cmd_list(args.base_dir)
    if args.cmd == "add":
        return cmd_add(args.base_dir, args)
    if args.cmd == "close":
        return cmd_close(args.base_dir, args)
    if args.cmd == "score":
        return cmd_score(args.base_dir, args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
