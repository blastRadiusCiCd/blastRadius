# DRIVER-AUTOSTART-2026-12-20 — unlock counts in the direction view + the driver that starts unstarted ratified work

Robb's direct order, 2026-12-20 01:16 CST. Built by Phoenix (subagent track, chair-dispatched). Production OFF throughout.

## The diagnosis (Robb's question: why did a fix that unlocks 61 legs sit untouched?)

From tonight's evidence: the direction view listed work flat — no leverage ranking — and the stall kick (direction-check step 2E) only kicks tracks that exist. WRK:000001D4 had no live track, so there was nothing to kick. Unstarted ratified work was invisible to the driver: nothing in the machinery had the job of STARTING it, so it waited for a human pick in a flat list.

## Half (a) — unlock counts + leverage sort (direction_view.py)

- Every row now carries `unlock_count`: the number of DISTINCT open (not Done/Cancelled) work items that name one of the row's atomic item ids in their `depends_on`, computed at generation from the work-index fold (`unlock_dependents` / `apply_unlock_counts` in direction_view.py — the same reverse-dependency relation MQ2 answers "what is it holding up" from; one fold, two surfaces). A folded row takes the distinct union over its items minus its own ids; a row with no work-index items carries 0. Every row carries the count.
- The count rides direction.json (`unlock_count` + `unlock_items` per row) and direction.acl (`unlock_count=` on every DIR row). The .md rendering names it per row ("Unlocks: N open item(s)...") and the coverage block names the positive-row count, the max, and the top item.
- Rows SORT by it (`sort_rows_by_unlock`): the SPEED and UTILIZATION sections keep their standing head rank (Robb's orders of 2026-12-18 17:43 and 2026-12-19 14:57 — those sections rank by their own measured logic); every later row is emitted in unlock_count-descending order, stable on ties. The RULE:DIRECTION ACL line carries `leverage_sort=UNLOCK-COUNT-DESC; driver_autostart=STEP-2F-TOP-UNSTARTED-RATIFIED`, and the standing rules in direction.json carry the rule in words.
- A fold failure in the ranking pass degrades counts to 0 with a named source error — the view still emits.

Backup: direction_view.py.bak-20261220-unlockdriver.

## Half (b) — driver auto-start (driver_autostart.py, new; direction-check step 2F)

- `decide` — deterministic, from the records alone. Candidate = a work item that is RATIFIED (landed `board_verdict` stamp on its own row: approved / changed / carried-under-objection, the src_ratified vocabulary), NOT STARTED (status exactly "Not started"), and STARTABLE:
  - not covered by a live track in state/direction-inflight.json (skip reason COVERED);
  - dependency-satisfied — every `depends_on` entry Done in the fold (DEPS-UNMET);
  - boundary-clean under the view's own closed code sets over the item's own record (title + done_gate): the refusal screens run first (ROBB-DECISION, PRODUCTION-FLIP — tested directly against direction_view's `_DOWNSTREAM` patterns, because downstream_code's table order lets a generic BOARD-VOTE match on the word "ratified" shadow a refusal phrase), then `costly_for` (COSTLY-SEND / COSTLY-SPEND / COSTLY-PRODUCTION-FLIP / COSTLY-SEAT-CALLS). The driver auto-starts build/check tracks only — never a send, a payment, a deletion, or a production action.
- Candidates rank by unlock count (the same fold as half (a)), ties by item id. A LANE is a live-track slot in direction-inflight.json; a lane is free when the live track count is below AUTOSTART_LANE_CAP = 4 (the driver's declared bound — basis: the inflight registry's own seeded concurrency, four chair tracks at the 2026-12-16 seeding; env DV_AUTOSTART_LANE_CAP overrides). One run starts at most ONE item — the top. NO-START reasons are a closed set: NOTHING-UNSTARTED, LANES-FULL.
- `run` — on START: the track is written to direction-inflight.json FIRST (name `driver-autostart <WRK id>`, covers the item, spawned_by driver-autostart), then the item's work-index row transitions to In progress via the work_index tooling (`work_index.py --index <target> transition`), then the start is appended to state/driver-autostart.jsonl. If the transition fails, the track entry is removed again — no phantom track. Every evaluation (decide or run) ledgers its decision with its reason: the driver's decisions are a census, not a memory.
- `release --wrk <id>` — the unwind for a start whose worker spawn failed: removes the track, returns the row to Not started, ledgers the release. The item re-presents as a candidate on the next decision.
- Wiring: the direction-check-15m job gains step 2F (after the 2E stall kick, before the standing-authority step): run the driver; on START, spawn the named item's worker as the run's first spawn in the same step; on a failed spawn, release in the same run; on NO-START, log the reason. The step text forbids substituting a different item and forbids a second start in the same run.

## Batteries

- battery_unlock_counts.py — 14/14 PASS (distinct-open-dependent counting with Done/Cancelled excluded; folded-row union minus own ids; non-index rows carry 0; stats; SPEED/UTILIZATION head rank preserved; descending sort; stable ties).
- battery_driver_autostart.py — 21/21 PASS (START + ranking + the DEPS-UNMET / ROBB-DECISION / COSTLY-SEND skips; run writes track first and transitions the row; next decision starts the next candidate; release unwinds fully and the item is a candidate again; LANES-FULL with the top named; COVERED never double-starts; NOTHING-UNSTARTED).
- Regressions: battery_kick_trigger.py PASS. battery_idle_ratified.py: 0 failures, including its LIVE case (the full generator ran end-to-end with the unlock pass in the main flow; live counts idle_item_rows=7, ratified_unfixed_rows=230). battery_direction_accounting.py: 0 failures. battery_manager_blocks.py: 40/40 PASS. battery_direction_view.py was not run as a standalone battery — the live generation it would exercise ran inside battery_idle_ratified's LIVE case instead.
- Live emission proof (from the battery_idle_ratified generation): direction.json carries unlock_count on 495/495 rows (15 positive; top row unlocks 8 open items); direction.acl carries unlock_count= on all 544 DIR rows; the rows after the SPEED and UTILIZATION head sections are in unlock_count-descending order; the emitted RULE:DIRECTION line carries both `leverage_sort=UNLOCK-COUNT-DESC` and `driver_autostart=STEP-2F-TOP-UNSTARTED-RATIFIED`.

## Done criteria (the gate for the two-independent-call check)

Two independent bench calls return VERIFIED on this record showing: (1) every direction row carries an unlock count computed from the work-index depends_on fold, with rows sorted by it below the SPEED and UTILIZATION head sections; (2) driver_autostart.py's decision battery passes its start, no-start, lane-full, covered, deps-unmet, safety-skip and nothing-unstarted cases; (3) the direction check's step 2F wires the driver as specified; and no unresolved CONCERN.

## Filing

Filed as its own work item via work_intake.py (twin-checked first against the canonical index — zero rows covering unlock counts or driver auto-start): **WRK:000005FD** (task INTAKE-000005FD). The first mint attempt died on the known door-timeout AllocationDefect; the canonical fold was verified empty of the filing before the single retry, which landed.

## Two-call check (the done-gate) — PASSED 2026-12-20 ~02:05 CST

Packet: agent-system-notes/toolshop/check-driver-autostart-20261220/packet.md (full) and packet-lean.md (same exhibits, driver code trimmed to decision/start/release). Returns in the same directory.

- **Cami (google-gemini API route): VERIFIED** — sufficiency ledger, all five exhibits (a) INLINED, no defect named.
- **Jensen (NVIDIA NIM): VERIFIED** — full sufficiency ledger and per-claim verification with quoted code for all three gated things; no unresolved CONCERN. Two non-blocking observations, both resolved here: (i) the packet's Exhibit 3 inlined only the first source line of the RULE:DIRECTION string (the generator concatenates two source strings) — the EMITTED line in state/direction.acl carries both tokens, verified above; (ii) the deferred regression results — appended in the Batteries section above.

Transport failures en route (not verdicts, each named): jensen 4× connection-closed/empty on the full packet before the lean packet landed; luna 900s timeout; vega Groq TPD 429 then ITPM 413 (packet 7,807 input tokens over her model's 7,000/min); rhea OpenRouter daily free budget exhausted; elon Groq 429; cami Gemini 429 twice before landing; cloud Workers AI daily neuron allocation exhausted. Cohere and Zara were excluded per standing rulings (hard-line fail / capability fail).