#!/usr/bin/env python3
"""Backlog graph tool (BACKLOG-GRAPH-DESIGN.md v2).

Usage:
  graph-tool.py validate <backlog-graph.jsonl>
  graph-tool.py ready    <backlog-graph.jsonl> [more-graphs...]

validate: schema sanity (unique ids, tasks require title/executor/status/priority),
          dangling depends_on ids, dependency cycles, evidence validation for
          done tasks (including backfills), and corrected rollup rule. The
          rollup rule traverses depends_on from each done task to its
          prerequisites: a task may be marked done only when every prerequisite
          in its depends_on list is done and carries valid evidence.
          depends_on points from dependent task toward prerequisites;
          completion evidence rolls up from prerequisites into the dependent.
ready:    prints tasks whose status is 'ready', plus queued tasks that
          become ready (all deps done) and whose constraint tokens are
          not saturated on the GLOBAL board (constraints.json beside
          this script) by claimed/in-flight tasks across ALL graphs
          passed on the command line. Ordered by effective priority
          (with inheritance from dependents), then id.
The single writer/assigner only: this tool reads; status changes are made
by editing the task record and appending to backlog-events.jsonl.
"""
import json, sys, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PRIO = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}

def load(path):
    nodes = []
    for ln, line in enumerate(open(path), 1):
        line = line.strip()
        if not line:
            continue
        try:
            nodes.append(json.loads(line))
        except Exception as e:
            print(f"PARSE-ERROR {path}:{ln}: {e}")
            sys.exit(2)
    return nodes


def _is_absence_lexicon_violation(text):
    if not text:
        return "empty"
    lowered = str(text).strip().lower()
    lexicon = [
        "done", "verified", "looks good", "should be fine", "trust me",
        "completed", "finished", "all set", "okay", "good",
        "passed", "checks out", "looks correct", "seems right",
        "task complete", "i believe it's done", "should pass", "looks fine"
    ]
    for phrase in lexicon:
        if phrase == lowered or phrase in lowered:
            return phrase
    return None


def _validate_evidence(task_id, evidence):
    if isinstance(evidence, dict):
        for field in ("uri", "sha256", "kind", "subject"):
            if field not in evidence:
                return f"missing required field: {field}"
        if evidence.get("subject") != task_id:
            return f"subject does not match task id (got {evidence.get('subject')})"
        sha256 = str(evidence.get("sha256", "")).lower().strip()
        if sha256 == "to-be-computed":
            pass  # allowed for backfill artifacts
        elif len(sha256) != 64 or not all(c in "0123456789abcdef" for c in sha256):
            return "sha256 must be 64 character lowercase hex string or 'TO-BE-COMPUTED' for backfills"
        if evidence.get("kind") not in {
                "return-file", "battery-output", "checker-verdict", "measurement"}:
            return f"invalid kind: {evidence.get('kind')}"
        return None
    else:
        violation = _is_absence_lexicon_violation(evidence)
        if violation:
            return f"absence-lexicon hard reject: '{violation}'"
        return "evidence must be a structured object"


def validate(path):
    nodes = load(path)
    all_nodes = {}
    tasks = {}
    errs = []
    seen = set()
    for node in nodes:
        if "id" not in node or not node.get("id"):
            errs.append("node missing id")
            continue
        nid = node["id"]
        if nid in seen:
            errs.append(f"duplicate id: {nid}")
        seen.add(nid)
        all_nodes[nid] = node
        if node.get("type") == "task":
            for field in ("title", "executor", "status", "priority"):
                if field not in node or not str(node.get(field, "")).strip():
                    errs.append(f"{nid}: missing required field '{field}'")
            if node.get("priority") not in PRIO:
                errs.append(f"{nid}: bad priority {node.get('priority')}")
            tasks[nid] = node
    ids = set(all_nodes.keys())
    for t in tasks.values():
        for d in t.get("depends_on", []):
            if d not in ids:
                errs.append(f"{t['id']}: dangling depends_on {d}")
    # evidence gate for every done node
    for nid, node in all_nodes.items():
        if node.get("status") != "done":
            continue
        evidence = node.get("evidence")
        if not evidence:
            errs.append(f"{nid}: missing evidence")
            continue
        ev_err = _validate_evidence(nid, evidence)
        if ev_err:
            errs.append(f"{nid}: {ev_err}")
    # rollup rule (corrected): a task may be marked done only when every
    # prerequisite (depends_on) is done with valid evidence. Traverses
    # depends_on from dependent into prerequisites; evidence rolls up from
    # prerequisites into the dependent task.
    for nid, node in all_nodes.items():
        if node.get("status") != "done":
            continue
        for d in node.get("depends_on", []):
            if d not in all_nodes:
                continue
            prereq = all_nodes[d]
            if prereq.get("status") != "done":
                errs.append(f"{nid}: BLOCKED-BY {d} (prerequisite not done)")
                continue
            ev_err = _validate_evidence(d, prereq.get("evidence"))
            if ev_err:
                errs.append(f"{nid}: BLOCKED-BY {d} (evidence: {ev_err})")
    # cycle check (DFS) - existing
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {i: WHITE for i in tasks}
    def dfs(u, stack):
        color[u] = GRAY
        for v in tasks[u].get("depends_on", []):
            if v not in tasks:
                continue
            if color[v] == GRAY:
                errs.append(f"cycle: {' -> '.join(stack + [u, v])}")
            elif color[v] == WHITE:
                dfs(v, stack + [u])
        color[u] = BLACK
    for i in tasks:
        if color[i] == WHITE:
            dfs(i, [])
    if errs:
        print("INVALID")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print(f"VALID {path}: {len(tasks)} tasks, {len(nodes)} nodes")


def ready(paths):
    board = {c["id"]: c["capacity"] for c in
             json.load(open(os.path.join(HERE, "constraints.json")))["constraints"]}
    tasks = {}
    for p in paths:
        for n in load(p):
            if n.get("type") == "task":
                tasks[n["id"]] = n
    live = {}
    for t in tasks.values():
        if t.get("status") in ("claimed", "in-flight"):
            for tok in t.get("constraints", []):
                live[tok] = live.get(tok, 0) + 1
    eff = {i: PRIO[t["priority"]] for i, t in tasks.items()}
    changed = True
    while changed:
        changed = False
        for t in tasks.values():
            for d in t.get("depends_on", []):
                if d in eff and eff[t["id"]] < eff[d]:
                    eff[d] = eff[t["id"]]
                    changed = True
    out = []
    for t in tasks.values():
        if t.get("status") == "ready":
            out.append((eff[t["id"]], t["id"], "READY"))
        elif t.get("status") == "queued" and all(
                tasks.get(d, {}).get("status") == "done" for d in t.get("depends_on", [])):
            sat = [tok for tok in t.get("constraints", [])
                   if board.get(tok) is not None and live.get(tok, 0) >= board[tok]]
            if not sat:
                out.append((eff[t["id"]], t["id"], "PROMOTABLE"))
    for _, tid, kind in sorted(out):
        t = tasks[tid]
        print(f"{kind} {tid} [{t['priority']}] {t['title']} (executor: {t['executor']})")
    if not out:
        print("ready set empty")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "validate":
        validate(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "ready":
        ready(sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)