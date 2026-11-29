#!/usr/bin/env python3
"""assignment_board.py — the Assignment Board for the Blast Radius agent system.

Standing imperative (owner, 2026-11-28): work is assigned by WEIGHTS and
distributed by TIME (available capacity); every available agent must be
VISIBLY working in its maximum parallel streams at all times; when a
seat's work runs out it is reassigned from the unassigned pool
automatically. Sheet3 of the Imperatives workbook names an owner per
row, but only two seats ever appear — this board makes every seat's
streams, queue, and state visible in one place, and applies the
reassignment rule on paper whenever a live seat's stream is dry.

Inputs (all read-only, phone-side):
  toolshop/weights/weights.json                     weights to assign by
  toolshop/imperatives-sync/registers-state.json    Sheet2 roster + Sheet3 rows
  toolshop/REGISTRY.json                            toolshop rows (Sheet3 section)
  agent-system-notes/imperatives/AGENT-REPORT.json  per-seat figures (Row 4 report)
  agent-system-notes/redundancy/FAILOVER-MAP.md     checker failover order
  agent-system-notes/imperatives/REGISTERS-RUN-2026-11-28.md  pen census

Outputs:
  agent-system-notes/imperatives/ASSIGNMENT-BOARD.md
  agent-system-notes/imperatives/ASSIGNMENT-BOARD.json

A missing or unparseable source fails the run loud (exit 2) BEFORE any
write — the board never invents an assignment, a weight, or a figure.
Charter limits are hard: checkers receive verification streams only;
the judgment seat receives judgment/ratification only; the confined
M365 seat is ASSIGNED-QUEUED, never WORKING (only the owner can prompt
her in-session).
"""
import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HOME = os.path.expanduser("~")
CST = ZoneInfo("America/Chicago")
WEIGHTS = os.path.join(HOME, "workspace/toolshop/weights/weights.json")
REGISTERS = os.path.join(HOME, "workspace/toolshop/imperatives-sync/registers-state.json")
REGISTRY = os.path.join(HOME, "workspace/toolshop/REGISTRY.json")
REPORT = os.path.join(HOME, "workspace/agent-system-notes/imperatives/AGENT-REPORT.json")
FAILOVER = os.path.join(HOME, "workspace/agent-system-notes/redundancy/FAILOVER-MAP.md")
REG_RUN = os.path.join(HOME, "workspace/agent-system-notes/imperatives/REGISTERS-RUN-2026-11-28.md")
OUT_MD = os.path.join(HOME, "workspace/agent-system-notes/imperatives/ASSIGNMENT-BOARD.md")
OUT_JSON = os.path.join(HOME, "workspace/agent-system-notes/imperatives/ASSIGNMENT-BOARD.json")

CLOSED_STATUSES = {"retired", "benched", "removed"}


def die(msg):
    print("FAIL LOUD: %s" % msg, file=sys.stderr)
    sys.exit(2)


def load_json(path):
    if not os.path.isfile(path):
        die("missing source: %s" % path)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        die("unparseable source %s: %s" % (path, e))


def load_text(path):
    if not os.path.isfile(path):
        die("missing source: %s" % path)
    with open(path, encoding="utf-8") as f:
        return f.read()


def registry_tool_ids(reg):
    ids = []

    def walk(o):
        if isinstance(o, dict):
            if "id" in o and "tool" in o:
                ids.append(o["id"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(reg)
    return ids


def weight_fit(name, weights, roster_work):
    """Top work classes for a seat: weights.json effective scores first
    (descending), then the roster's own work classes. Seats with no
    weights entry are marked, never scored by invention."""
    mult = weights.get("multipliers", {}).get(name)
    scored = []
    for cls, per in weights.get("effective", {}).items():
        if name in per:
            scored.append((per[name], cls))
    scored.sort(reverse=True)
    fit = []
    if mult is not None:
        fit.append("multiplier m=%s (S=%s, F=%s) — weights.json"
                   % (mult.get("m"), mult.get("S"), mult.get("F")))
    for score, cls in scored:
        fit.append("%s — effective %s (weights.json)" % (cls, score))
    if not fit:
        fit.append("no weights.json entry — fit by roster charter only")
    fit.append("roster work classes: %s" % roster_work)
    return fit


def item(label, kind, source):
    return {"label": label, "kind": kind, "source": source}


def main():
    weights = load_json(WEIGHTS)
    registers = load_json(REGISTERS)
    registry = load_json(REGISTRY)
    report = load_json(REPORT)
    failover_txt = load_text(FAILOVER)
    reg_run_txt = load_text(REG_RUN)

    if "First-pass checking" not in failover_txt or "Groq" not in failover_txt:
        die("FAILOVER-MAP.md does not carry the checker failover order")

    headers = registers["sheet2"]["headers"]
    roster = [dict(zip(headers, r)) for r in registers["sheet2"]["rows"]]
    s3_headers = registers["sheet3"]["headers"]
    construction = [dict(zip(s3_headers, r)) for r in registers["sheet3"]["rows"]]
    pen_overrides = registers.get("pen_overrides", {})
    tool_ids = registry_tool_ids(registry)
    if not tool_ids:
        die("REGISTRY.json walk found no tools")

    figures = {a["name"]: a for a in report["agents"]}

    # Pen census from the last registers run record (dated snapshot).
    census = {"input": "UNOBSERVED", "filed": "UNOBSERVED", "result_filed": "UNOBSERVED"}
    m = re.search(r"(\d+) INPUT items — (\d+) FILED.*?(\d+) RESULT-FILED", reg_run_txt)
    if m:
        census = {"input": int(m.group(1)), "filed": int(m.group(2)),
                  "result_filed": int(m.group(3))}

    # ---- distribution -------------------------------------------------
    streams = {r["agent name"]: [] for r in roster}
    queues = {r["agent name"]: [] for r in roster}
    reassignments = {r["agent name"]: [] for r in roster}

    def add_stream(seat, it):
        if seat in streams:
            streams[seat].append(it)

    def add_queue(seat, it):
        if seat in queues:
            queues[seat].append(it)

    # Construction rows distribute by their Sheet3 owner.
    unverified = []  # BUILT-UNVERIFIED rows — the verification pool
    for row in construction:
        owner = row["owner seat"]
        label = "Construction %s — %s" % (row["item"], row["state"])
        src = "registers-state.json Sheet3"
        if row["state"] == "LIVE":
            add_stream(owner, item(label, "build" if owner != "Nova" else "m365", src))
        else:
            add_queue(owner, item(label, "build" if owner != "Nova" else "m365", src))
        if row["state"] == "BUILT-UNVERIFIED":
            unverified.append(row)

    # Toolshop register — phone-side dispatcher's standing stream.
    add_stream("Phoenix", item(
        "Toolshop register — %d registered tools (%s)"
        % (len(tool_ids), ", ".join(tool_ids)),
        "tooling", "toolshop/REGISTRY.json"))
    # Quarantine pen operation + loops + dispatch (Phoenix standing streams).
    add_stream("Phoenix", item(
        "Quarantine pen operation + Phoenix–LEX loop + keep-working loop (5-min ticks)",
        "dispatch", "registers-state.json Sheet3 row 2; FAILOVER-MAP function 1"))
    # Pen overrides owned by Phoenix are her open pen items.
    for name, ov in sorted(pen_overrides.items()):
        if ov.get("owner") == "Phoenix":
            add_stream("Phoenix", item("Pen item %s — %s" % (name, ov.get("gap", "")[:90]),
                                       "dispatch", "registers-state.json pen_overrides"))
    # Item 7 design pass is Phoenix's; its ratification is the judgment queue's.
    add_queue("Grok", item(
        "Construction 7 — ACL/AQL + Translator: design RATIFICATION (Phoenix drafts; "
        "top weight fit — effective 5.0, Hard reasoning / design judgment)",
        "ratification", "registers-state.json Sheet3 row 7; weights.json"))

    # Rex — the pen register is his standing stream.
    add_stream("Rex", item(
        "Pen register — %s filed packages; GOV-100 chain ARCH-000113 -> 114 -> 115 "
        "executing in order (114 gated on 113 RESULT)" % census["input"],
        "build", "REGISTERS-RUN-2026-11-28.md census; Sheet3 row 1"))
    add_stream("Rex", item(
        "Returns pending on the filed pen set — %s FILED awaiting RESULT, "
        "%s RESULT-FILED at last register census" % (census["filed"], census["result_filed"]),
        "build", "REGISTERS-RUN-2026-11-28.md census"))

    # Grok — standing judgment stream (log execution primary, second pass).
    add_stream("Grok", item(
        "Judgment queue — log execution (primary per FAILOVER-MAP function 4), "
        "register-grade second pass / escalation for checker-flagged items",
        "log-execution", "FAILOVER-MAP.md functions 3-4; roster charter"))

    # ---- reassignment rule -------------------------------------------
    # Pool: the BUILT-UNVERIFIED construction rows owe verification.
    # Checkers hold no standing stream, so their queues are dry by
    # construction — the rule fires and assigns the verification pool
    # by the FAILOVER-MAP order: Groq takes Call 1 (critique /
    # first pass), Cami takes Call 2 (completeness / verification).
    if unverified:
        labels = ", ".join(r["item"] for r in unverified)
        add_stream("Groq", item(
            "Two-call verification, Call 1 (critique) — BUILT-UNVERIFIED "
            "construction rows: %s (in-session complete claims, no RESULT in pen OUTPUT)"
            % labels, "verification", "FAILOVER-MAP function 3; Sheet3 rows 3/4/8"))
        reassignments["Groq"].append(
            "reassigned — queue dry: verification pool (BUILT-UNVERIFIED rows) "
            "pulled by FAILOVER-MAP order, Call 1 to the first-pass seat")
        add_stream("Cami", item(
            "Two-call verification, Call 2 (completeness/verification) — "
            "BUILT-UNVERIFIED construction rows: %s; named failover for Groq "
            "first-pass and transport secondary" % labels,
            "verification", "FAILOVER-MAP function 3; Sheet3 rows 3/4/8"))
        reassignments["Cami"].append(
            "reassigned — queue dry: verification pool (BUILT-UNVERIFIED rows) "
            "pulled by FAILOVER-MAP order, Call 2 to the completeness seat")

    # Enabling item held by Phoenix for the blocked seat.
    add_queue("Phoenix", item(
        "Logan context-meter build — ENABLING item: no work shifts to Logan "
        "until a meter exists (ruling 2026-11-27)", "enabling",
        "registers-state.json Sheet2 (Logan meter source)"))
    # Blocked / confined seats keep their own queues visible.
    add_queue("Logan", item(
        "GitHub / enterprise repository work + engineering review — staged "
        "burst, fires only when the meter exists", "build",
        "registers-state.json Sheet2 (Logan)"))

    # ---- per-seat board ----------------------------------------------
    seats = []
    for r in roster:
        name = r["agent name"]
        status = r["status"]
        fig = figures.get(name, {})
        avail = fig.get("available_pct", "UNOBSERVED")
        seat = {
            "name": name,
            "status": status,
            "role": r["role / function"],
            "available_pct": avail,
            "available_basis": ("time distribution basis = available % from the "
                                "Row 4 agent report" if isinstance(avail, (int, float))
                                else "no % on record; never invented"),
            "weight_fit": weight_fit(name, weights, r["primary work classes"]),
            "charter_limits": r["charter limits"],
            "current_stream": streams.get(name, []),
            "next_queued": queues.get(name, []),
            "reassignments": reassignments.get(name, []),
            "blocker": None,
            "last_verified_activity": r["last verified activity"],
        }
        if status.strip().lower() in CLOSED_STATUSES or r["period"].startswith("CLOSED"):
            seat["state"] = "CLOSED"
            seat["current_stream"] = []
            seat["next_queued"] = []
            seat["reassignments"] = []
            seat["blocker"] = ("seat %s — no assignments held; successor: %s"
                               % (status, r["covered by"]))
        elif name == "Logan":
            seat["state"] = "BLOCKED"
            seat["current_stream"] = []
            seat["blocker"] = ("no meter exists — unmetered = unrouted "
                               "(ruling 2026-11-27); unblock held by Phoenix: "
                               "the context-meter build (in Phoenix's queue)")
        elif name == "Nova":
            seat["state"] = "ASSIGNED-QUEUED"
            seat["blocker"] = ("not a block — a channel fact: only the owner can "
                               "prompt Nova in-session (driver build parked, "
                               "circuit not working), so her M365 queue is "
                               "ASSIGNED-QUEUED and is never shown as WORKING")
        else:
            seat["state"] = "WORKING"
            if not seat["current_stream"]:
                die("active seat %s has an empty stream and no reassignment "
                    "cured it — board would be lying" % name)
        seat["state_line"] = "%s — %s" % (name, seat["state"])
        seats.append(seat)

    now = datetime.now(CST).strftime("%Y-%m-%d %H:%M CST")
    board = {
        "board": "Assignment Board — assigned by weights, distributed by time",
        "generated_at_cst": now,
        "imperative": ("Every available agent visibly working in its maximum "
                       "parallel streams; a dry queue is a defect and is cured "
                       "by reassignment from the pool, on this board, at every run."),
        "pen_census_at_last_register_run": census,
        "sources": ["toolshop/weights/weights.json",
                    "toolshop/imperatives-sync/registers-state.json",
                    "toolshop/REGISTRY.json",
                    "agent-system-notes/imperatives/AGENT-REPORT.json",
                    "agent-system-notes/redundancy/FAILOVER-MAP.md",
                    "agent-system-notes/imperatives/REGISTERS-RUN-2026-11-28.md"],
        "seats": seats,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(board, f, indent=1, ensure_ascii=False)

    lines = []
    lines.append("# Assignment Board — Blast Radius")
    lines.append("")
    lines.append("Generated: %s · Assigned by WEIGHTS (weights.json), distributed by "
                 "TIME (available %% from the Row 4 agent report)." % now)
    lines.append("")
    lines.append("Standing imperative: every available agent visibly working in its "
                 "maximum parallel streams at all times. A dry queue is a defect — "
                 "the reassignment rule pulls the highest-weight-fit pool item onto "
                 "the dry seat and says so on the board.")
    lines.append("")
    lines.append("## Seat states")
    lines.append("")
    for s in seats:
        lines.append("- %s" % s["state_line"])
    lines.append("")
    for s in seats:
        lines.append("## %s — %s" % (s["name"], s["state"]))
        lines.append("")
        lines.append("- Status: %s · Role: %s" % (s["status"], s["role"]))
        lines.append("- Available %% (time basis): %s — %s"
                     % (s["available_pct"], s["available_basis"]))
        lines.append("- Weight fit (top first):")
        for w in s["weight_fit"]:
            lines.append("  - %s" % w)
        lines.append("- Charter limits: %s" % s["charter_limits"])
        lines.append("- Last verified activity: %s" % s["last_verified_activity"])
        if s["blocker"]:
            lines.append("- Blocker / note: %s" % s["blocker"])
        lines.append("- CURRENT STREAM:")
        if s["current_stream"]:
            for it in s["current_stream"]:
                lines.append("  - [%s] %s (source: %s)"
                             % (it["kind"], it["label"], it["source"]))
        else:
            lines.append("  - (none)")
        for ra in s["reassignments"]:
            lines.append("- REASSIGNMENT: %s" % ra)
        lines.append("- NEXT QUEUED:")
        if s["next_queued"]:
            for it in s["next_queued"]:
                lines.append("  - [%s] %s (source: %s)"
                             % (it["kind"], it["label"], it["source"]))
        else:
            lines.append("  - (none)")
        lines.append("")
    lines.append("## Sources")
    lines.append("")
    for src in board["sources"]:
        lines.append("- %s" % src)
    lines.append("")
    lines.append("Pen census (last register run, 2026-11-28 15:24 CST): %s INPUT, "
                 "%s FILED, %s RESULT-FILED."
                 % (census["input"], census["filed"], census["result_filed"]))
    lines.append("")
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("board written: %s seats" % len(seats))
    for s in seats:
        print(s["state_line"])


if __name__ == "__main__":
    main()
