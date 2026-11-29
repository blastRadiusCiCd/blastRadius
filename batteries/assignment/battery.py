#!/usr/bin/env python3
"""battery.py — acceptance checks for the Assignment Board.

Re-reads the generated board (ASSIGNMENT-BOARD.json) against its
sources and proves:
  1. every roster seat appears on the board exactly once;
  2. no active seat has an empty current stream without either a
     reassignment on record or a BLOCKED state with a named blocker;
  3. no seat is assigned outside its charter limits (stream kinds);
  4. CLOSED seats hold no assignments;
  5. every Sheet3 row (construction + toolshop + pen overrides) matches
     a board stream or a named queue;
  6. the confined M365 seat is ASSIGNED-QUEUED, never WORKING; the gated
     seat (Logan) is BLOCKED with the unblock holder named; the removed
     seat (Kimi) is CLOSED, holds nothing, and no enabling item for her
     sits in the dispatcher's queue.
Prints PASS/FAIL counts and exits non-zero on any failure.
"""
import json
import os
import sys

HOME = os.path.expanduser("~")
BOARD = os.path.join(HOME, "workspace/agent-system-notes/imperatives/ASSIGNMENT-BOARD.json")
REGISTERS = os.path.join(HOME, "workspace/toolshop/imperatives-sync/registers-state.json")
REGISTRY = os.path.join(HOME, "workspace/toolshop/REGISTRY.json")

ALLOWED_STREAM_KINDS = {
    "Groq": {"verification"},
    "Cami": {"verification", "transport"},
    "Grok": {"judgment", "ratification", "log-execution", "verification"},
    "Nova": {"m365"},
    "Rex": {"build"},
    "Logan": set(),
}

passed = []
failed = []


def check(name, ok, detail=""):
    (passed if ok else failed).append(name)
    print("%s %s%s" % ("PASS" if ok else "FAIL", name,
                       (" — " + detail) if detail and not ok else ""))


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


def main():
    with open(BOARD, encoding="utf-8") as f:
        board = json.load(f)
    with open(REGISTERS, encoding="utf-8") as f:
        registers = json.load(f)
    with open(REGISTRY, encoding="utf-8") as f:
        registry = json.load(f)

    headers = registers["sheet2"]["headers"]
    roster_names = [dict(zip(headers, r))["agent name"]
                    for r in registers["sheet2"]["rows"]]
    seats = board["seats"]
    board_names = [s["name"] for s in seats]
    by_name = {s["name"]: s for s in seats}

    # 1. every roster seat exactly once
    check("every roster seat appears exactly once",
          sorted(board_names) == sorted(roster_names)
          and len(board_names) == len(set(board_names)),
          "board=%s roster=%s" % (board_names, roster_names))

    # 2. no dry active seat without cure or blocker
    dry = []
    for s in seats:
        if s["status"] == "active" and not s["current_stream"]:
            if not (s["reassignments"] or
                    (s["state"] == "BLOCKED" and s["blocker"])):
                dry.append(s["name"])
    check("no active seat has an empty stream without reassignment or BLOCKED reason",
          not dry, "dry: %s" % dry)

    # 3. charter limits on stream kinds
    bad = []
    for s in seats:
        allowed = ALLOWED_STREAM_KINDS.get(s["name"])
        if allowed is None:
            continue
        for it in s["current_stream"]:
            if it["kind"] not in allowed:
                bad.append("%s:%s" % (s["name"], it["kind"]))
    check("no seat is assigned outside its charter limits", not bad,
          "violations: %s" % bad)

    # 4. CLOSED seats hold nothing
    held = [s["name"] for s in seats if s["state"] == "CLOSED"
            and (s["current_stream"] or s["next_queued"])]
    check("CLOSED seats hold no assignments", not held, "holding: %s" % held)

    # 5. every Sheet3 row is on a stream or a named queue
    all_labels = []
    for s in seats:
        for it in s["current_stream"] + s["next_queued"]:
            all_labels.append(it["label"])
    blob = "\n".join(all_labels)
    s3_headers = registers["sheet3"]["headers"]
    missing = []
    for r in registers["sheet3"]["rows"]:
        row = dict(zip(s3_headers, r))
        if row["item"] not in blob:
            missing.append(row["item"])
    check("every Sheet3 construction row matches a board stream or queue",
          not missing, "missing: %s" % missing)
    tool_ids = registry_tool_ids(registry)
    phx = by_name.get("Phoenix", {"current_stream": []})
    phx_blob = "\n".join(it["label"] for it in phx["current_stream"])
    missing_tools = [t for t in tool_ids if t not in phx_blob]
    check("every toolshop register row is in the Phoenix stream",
          not missing_tools, "missing: %s" % missing_tools)
    missing_pen = []
    for name, ov in registers.get("pen_overrides", {}).items():
        owner = by_name.get(ov.get("owner"), {})
        oblob = "\n".join(it["label"] for it in
                          owner.get("current_stream", []) + owner.get("next_queued", []))
        if name not in oblob:
            missing_pen.append(name)
    check("every pen override row matches its owner's stream or queue",
          not missing_pen, "missing: %s" % missing_pen)

    # 6. special states told truthfully
    nova = by_name.get("Nova", {})
    check("Nova is ASSIGNED-QUEUED, never WORKING",
          nova.get("state") == "ASSIGNED-QUEUED",
          "Nova state=%s" % nova.get("state"))
    g = by_name.get("Logan", {})
    check("Logan is BLOCKED with the unblock holder named",
          g.get("state") == "BLOCKED" and g.get("blocker")
          and "Phoenix" in g["blocker"],
          "Logan state=%s blocker=%s" % (g.get("state"), g.get("blocker")))
    kimi = by_name.get("Kimi", {})
    check("Kimi (REMOVED) is CLOSED and holds no stream or queue",
          kimi.get("state") == "CLOSED"
          and not kimi.get("current_stream") and not kimi.get("next_queued"),
          "Kimi state=%s stream=%s queue=%s"
          % (kimi.get("state"), kimi.get("current_stream"), kimi.get("next_queued")))
    phx_labels = "\n".join(it["label"] for it in
                           by_name.get("Phoenix", {}).get("current_stream", [])
                           + by_name.get("Phoenix", {}).get("next_queued", []))
    check("no Kimi enabling item in the Phoenix queue",
          "Kimi" not in phx_labels, "Phoenix items: %s" % phx_labels)

    # 7. visibility fields present for every seat
    invis = [s["name"] for s in seats
             if not s["weight_fit"] or "available_pct" not in s or not s["state"]]
    check("every seat shows weight fit, available %, and a state",
          not invis, "invisible: %s" % invis)

    print("BATTERY: PASS %d / FAIL %d / TOTAL %d"
          % (len(passed), len(failed), len(passed) + len(failed)))
    if failed:
        print("FAILURES: %s" % failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
