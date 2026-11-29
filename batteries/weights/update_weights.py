#!/usr/bin/env python3
"""Weight updater: recomputes seat performance multipliers
from the logs and applies them to the approved capability
matrix. Deterministic arithmetic only - no seat reviews
its own numbers, and no number moves without log evidence.

Evidence:
  Grok  <- spend ledger (notes carry PASS / FAILED; all
           rows count toward cost)
  Rex   <- return watcher log (RESULT = success; HELD,
           DELTA, BUNDLE = neutral, excluded)
  Phoenix <- conductor events (FIRED verdict true/false)
  others <- no adapter yet = NO EVIDENCE, never moved

Formula (fixed; changing it is a build, not a judgment):
  E = (S + 1) / (S + F + 2)          smoothed success rate
  M_raw = 0.5 + E                    bounded 0.5 .. 1.5
  M_new = 0.5 * M_old + 0.5 * M_raw  progressive blend
Effective class weight = base (from the approved doc)
times the seat multiplier, clamped to 0..5."""
import argparse, csv, json, os

BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

def parse_base_matrix(doc_path):
    seats, matrix = [], {}
    in_table = False
    for ln in open(doc_path):
        ln = ln.strip()
        if ln.startswith("| Task class"):
            seats = [c.strip() for c in ln.strip("|").split("|")][1:]
            in_table = True
            continue
        if in_table:
            if not ln.startswith("|") or "---" in ln:
                if matrix:
                    break
                continue
            cells = [c.strip() for c in ln.strip("|").split("|")]
            try:
                matrix[cells[0]] = {s: float(v) for s, v in zip(seats, cells[1:])}
            except ValueError:
                continue
    return seats, matrix

def grok_evidence(ledger):
    S = F = 0
    cost = 0.0
    if not os.path.exists(ledger):
        return S, F, cost
    for row in csv.DictReader(open(ledger), delimiter="\t"):
        try:
            cost += float(row.get("cost_usd") or 0)
        except ValueError:
            pass
        notes = (row.get("notes") or "")
        if "PASS" in notes:
            S += 1
        elif "FAILED" in notes:
            F += 1
    return S, F, cost

def rex_evidence(returns_log):
    S = F = 0
    if not os.path.exists(returns_log):
        return S, F, None
    for ln in open(returns_log):
        parts = ln.rstrip("\n").split("\t")
        if len(parts) >= 4 and parts[3] == "RESULT":
            S += 1
    return S, F, None

def phoenix_evidence(events_log):
    S = F = 0
    if not os.path.exists(events_log):
        return S, F, None
    for ln in open(events_log):
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        if ev.get("action") == "FIRED":
            if ev.get("verdict"):
                S += 1
            else:
                F += 1
    return S, F, None

def main():
    ap = argparse.ArgumentParser()
    d = os.path.join(BASE, "workspace", "agent-system-notes")
    ap.add_argument("--doc", default=os.path.join(d, "grok-seat", "TOKEN-WEIGHT-SYSTEM-DRAFT.md"))
    ap.add_argument("--ledger", default=os.path.join(d, "grok-seat", "spend-ledger.tsv"))
    ap.add_argument("--returns", default=os.path.join(BASE, "workspace", "toolshop", "watcher", "returns-log.tsv"))
    ap.add_argument("--events", default=os.path.join(BASE, "workspace", "toolshop", "conductor", "events.log"))
    ap.add_argument("--weights", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "weights.json"))
    a = ap.parse_args()

    seats, matrix = parse_base_matrix(a.doc)
    state = {"multipliers": {}}
    if os.path.exists(a.weights):
        state = json.load(open(a.weights))
    ev = {"Grok": grok_evidence(a.ledger), "Rex": rex_evidence(a.returns),
          "Phoenix": phoenix_evidence(a.events)}
    for seat in seats + ["Rex"]:
        S, F, cost = ev.get(seat, (0, 0, None))
        old = state["multipliers"].get(seat, {}).get("m", 1.0)
        if S + F == 0:
            print(f"{seat}: NO EVIDENCE - multiplier unchanged at {old:.3f}")
            state["multipliers"][seat] = {"m": old, "S": S, "F": F, "cost": cost}
            continue
        E = (S + 1) / (S + F + 2)
        m_new = 0.5 * old + 0.5 * (0.5 + E)
        print(f"{seat}: S={S} F={F} cost={cost if cost is None else round(cost, 4)} "
              f"E={E:.3f} multiplier {old:.3f} -> {m_new:.3f}")
        state["multipliers"][seat] = {"m": round(m_new, 4), "S": S, "F": F, "cost": cost}
    eff = {cls: {s: round(min(5.0, w * state["multipliers"].get(s, {}).get("m", 1.0)), 2)
                 for s, w in row.items()} for cls, row in matrix.items()}
    state["effective"] = eff
    json.dump(state, open(a.weights, "w"), indent=2)
    print("weights written:", a.weights)

if __name__ == "__main__":
    main()
