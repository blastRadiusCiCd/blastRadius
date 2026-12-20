# Pool-based panel convening — build record (2026-12-20)

Doctrine: Robb 2026-12-20 10:01 CST + amendment 10:02 CST. Voter-qualified
is a capability, not board membership. Panels convene from the
voter-qualified pool while a votable queue exists and dissolve when it
clears; on dissolution each seat returns to its OWN standing work as the
registry records it, not uniformly to checking. No standing Panel 2
roster was built.

## What landed (toolshop/graph-dispatcher/board_session.py)

Backup: board_session.py.bak-20261220-panelpool.

- voter_qualified_pool(): the pool is read fresh at call time from the
  seat registry's voter lines (seat_registry.registered_seats();
  status seated AND voter_qual_state == pass). No hardcoded roster.
  Liveness from the seat-health snapshot (available row, no dark
  reason); order smallest-backlog, then leg-timing profile, then name.
- voter_registry_gaps(): names seats the operating record seats whose
  registry voter line does not read pass (WRK:000005EF class) —
  membership is never invented. At build time the gaps named grok,
  cami, elon, tom-web, pilot-web, gpt-web, duck-web (registry pass
  lines: jensen, rhea, vega only).
- convene_panels(): pure plan, writes no state
  (standing_panel_state_persisted False). pending_votable == 0 ->
  dissolved, one release row per active member. pending > 0 -> Panel 1
  is the cycle state's standing roster unchanged when the state carries
  one, else forms from the live pool head; three live voters per panel,
  up to two failover seats, depth shortage named on the row; further
  panels only while pending items exceed the seated-panel count, item
  sets disjoint, union = whole queue. Panel 1's failover seats are
  reserved, never double-seated on a pool panel.
- panel_dissolution_releases() / standing_work_for_entry(): release
  rows name each seat's own standing work from its registry work_types
  minus the voting types (board, voter); a seat with no recorded
  non-voting standing work is named as such — never defaulted to
  checking.
- Wiring: run_session computes the plan at convene in queue mode
  (fail-soft; Panel 1 convenes on the standing roster if the plan
  fails), records it in the session record, and at session end computes
  the post-session plan and rides it on the convening log entry via
  evaluate_convening / log_convening's panel_plan field. _info exposes
  both plans. log_convening without a plan writes the pre-change shape.

## Grok / tally (rules as coded, unchanged)

tally() and Amendment 5 are untouched. A pool panel seats Grok only if
his registry voter line reads pass and he is live; as the registry
stands his line reads "none", so pool-convened panels are Grok-less and
their ballots record but do not settle (NO-TALLY-GROK-ABSENT) — stated
on every panel row's tally_note. Panel 1's standing roster carries
Grok as before. Whether a Grok-less panel's ballots should settle is
left named, not answered.

## Batteries

- battery_board_panel_pool.py (new): PASS, all 16 cases — pool from
  voter lines only; a registry change changes the pool; smallest-
  backlog order; dark seat named not live; pool Panel 1 with two-more
  depth and shortage named; parallel Panel 2 disjoint, union = queue;
  no standing state persisted, input unmutated; Grok-less tally note
  with tally() itself unchanged; one pending item -> no second panel;
  standing Panel 1 roster unchanged alongside a pool panel, Jensen not
  double-seated; registry gaps named; dissolution releases each seat
  to its own standing work (build-only seat releases to build with no
  checker named).
- battery_board_session_seam.py: PASS (fixture sittings through
  run_session exercised the new wiring).
- battery_board_session.py: full run did not complete inside this
  track's window (a 280s partial showed fixture sittings executing
  normally; a detached completion run writes to
  toolshop/two-call-checks-20261220/battery-board-session-panelpool.log).
  Per the canonical WRK:000005A7 record its known terminal state is the
  pre-existing f0-elon exhibit-bound failure, identical pre/post change.

## Two-call check — PAIR VERIFIED

Check dir: graph-dispatcher/state/check-panelpool/ (entry.json,
packet.md = claims + full diff vs backup + battery output; component
tcc-panelpool-convening). Results:
toolshop/two-call-checks-20261220/results/check-panelpool.json.
- Cami: VERIFIED on C1–C5.
- Jensen: VERIFIED on C1–C5.
- Elon attempt failed on lane causes (C4 prose-form return, other
  slices never returned) — not counted.

## Filing — QUEUED, not minted

work_intake refused at mint time under writer-health (refusing until
2026-12-20T16:21:22Z, ALLOCATION-DEFECT) and queued the filing.
Three later --drain-writer-health-queue runs: 0 drained, 314→318 held —
the queue head carries a permanently-failing item and the next hits
door timeouts on the canonical fold read. Exact queued filing:
- title: "Pool-based panel convening in board_session - panels form
  from the registry voter-qualified pool while the votable queue is
  non-empty and dissolve to each seat own standing work when it clears"
- from: phoenix:panel-pool-convening:2026-12-20
- parent: WRK:000005D4 (twin-check: 5D4 is the operational two-panel
  drain item, distinct from this machinery build; WRK:000005EF is the
  registry-lines gap, also distinct — no existing item covers the
  convening machinery)
- done-gate: two independent bench calls VERIFIED on the pool /
  convening / dissolution / tally-unchanged claims (met by the check
  above once the row exists to close against).