# Assignment Board — toolshop/assignment

Makes every agent's work visible in one place: who is working on what,
in which parallel streams, with what queued next — and cures a dry
queue by reassignment instead of letting a seat sit idle.

## Invoke

```text
python3 ~/workspace/toolshop/assignment/assignment_board.py
python3 ~/workspace/toolshop/assignment/battery.py
```

Outputs: `~/workspace/agent-system-notes/imperatives/ASSIGNMENT-BOARD.md`
(+ `.json` beside it).

## Inputs

- `toolshop/weights/weights.json` — the weights work is assigned by
  (per-seat multipliers + effective scores per work class).
- `toolshop/imperatives-sync/registers-state.json` — Sheet2 roster
  (status, capacity, charter limits) + Sheet3 construction rows and
  pen overrides (owners and states).
- `toolshop/REGISTRY.json` — the toolshop register rows.
- `agent-system-notes/imperatives/AGENT-REPORT.json` — per-seat
  available % (the TIME distribution basis) and figures.
- `agent-system-notes/redundancy/FAILOVER-MAP.md` — the checker
  failover order (first-pass primary, completeness secondary,
  judgment escalation).
- `agent-system-notes/imperatives/REGISTERS-RUN-2026-11-28.md` — the
  pen census from the last register run.

A missing or unparseable source fails the run loud before any write;
figures and weights are never invented. A seat with no weights.json
entry is marked "fit by roster charter only".

## The reassignment rule

At every run, after standing streams are distributed:

1. The pool is named: BUILT-UNVERIFIED rows (verification owed),
   READY / DESIGN OWED / NOT STARTED rows (build and design owed).
2. Any active seat whose current stream is empty is a defect. The
   tool pulls the highest-weight-fit pool item onto that seat and
   records the reason on the board as "reassigned — queue dry".
3. Charter limits are hard and are checked before fit: checkers
   (Groq/Cami) receive verification streams only, split by the
   failover order (Call 1 critique to the first-pass seat, Call 2
   completeness/verification to the second); the judgment seat
   receives judgment and design ratification only; the confined M365
   seat receives M365-lane items only and is shown ASSIGNED-QUEUED,
   never WORKING, because only the owner can prompt her in-session.
4. A seat that cannot lawfully take work is not dressed up as
   working: it is BLOCKED, with the blocker and the seat holding the
   unblock named (the meter build is an enabling item in the
   dispatcher's queue). Retired, benched, out, and removed seats are
   CLOSED and hold no assignments — a roster status of REMOVED renders
   CLOSED by state, with no stream, no queue, and no enabling item.

States: WORKING / ASSIGNED-QUEUED / BLOCKED (blocker + holder named) /
CLOSED.

## Staying current

Re-run `assignment_board.py` after any register sync
(`registers_sync.py apply`/`sync`), after the Row 4 agent report
refreshes, and after any weights update — the board is a pure
function of its sources, so a re-run is the refresh. Then run
`battery.py`; it must report ALL PASS before the board is cited.
