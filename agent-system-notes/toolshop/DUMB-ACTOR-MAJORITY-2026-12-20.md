# DUMB-ACTOR-MAJORITY — the whole-system record — 2026-12-20

**What this file is:** the one standing record for the
dumb-actor-majority design across the whole system, written
on Robb's direct order (2026-12-20 02:34 CST: "We need to get
it baked in immediately"). Until now the settled form existed
only in pieces — the Dec-15 architecture review for
packaging, the dumb-checker split audit for checkers. This
record unifies it. It is a write-up of settled direction,
assembled from the existing records only; every claim below
traces to the source record named at the end of its section,
and each claim was verified against that record before it
landed. Drafting: Grok portion calls (5 calls, one per source
record, $0.0398 total, labels dumbactor-draft-* in the
spend ledger); the verification pass was the chair side's and
gates everything here. Production OFF.

## Principle

Addressable components — dumb tools take the common/0%-risk
portion, seats get only the smallest differing slice, no
fragmentation/orphaning (Dec-19 doctrine, as recorded).

The measurement that grounds it: a check packet is about
two-thirds invariant by bytes. Full check corpus (108
packets, 1,417,123 bytes): 64.6% of bytes invariant (61.8%
strictly hash-identical + 2.8% near-identical); 62.6% by
instance count. The invariant share freezes once, in two
ways:

- **Same-item recurrence — 45.3 points** of all check bytes
  are identical elements repeated within the same item's
  packets (call 2 re-sends call 1's evidence wholesale).
  Freeze: carry the evidence once per item; call 2 and the
  slices receive only the delta + the claim units.
- **Cross-item recurrence — 16.5 points** are identical
  elements shared across different items' checks. Freeze by
  content hash: send the hash, not the bytes, when the seat
  already holds the element.

The genuinely varying mass (~35%) is dominated by claims
(75.6% of claim bytes are unique — the claims ARE the work),
provenance, and title. The generation-side form: segment at
generation into the named element ids, register each element
occurrence by sha256, and the freeze follows mechanically —
an element whose sha the seat already holds is sent as a
reference, not as bytes. The claims element is the work and
stays per-packet.

SOURCE: CHECK-COMPONENT-DECOMPOSITION-2026-12-19.md;
ALIGNMENT_SYNTHESIS (Dec-19 addressable-components doctrine)

## Packaging

- **Dumb actor:** the toolshop packager (packet-assembler,
  draft-assembler).
- **Portion it takes:** packet and draft assembly —
  evidence gathering, completeness judgment, evidence-ID
  assignment, hashing, signing, manifest. Wholeness is the
  packager's sender-side obligation, discharged before
  issue. The packager is also the single named home of
  context assembly: the other three assemblers call it
  (RB-9). The web-seat wrapper receives proven sets from
  the packager and drives them; it does not assemble
  (RB-8).
- **Slice that reaches a seat:** none of the assembly. The
  settled separation (Robb, 2026-12-15): **the packager
  builds, the Hub routes, the board judges** — what reaches
  a seat is the board's judgment over the finished packet,
  never the packet's construction. Directed pre-production:
  packet assembly moves out of the Hub's code into the
  packager; the Hub routes only (RB-1, §3).

SOURCE: TOTAL-ARCHITECTURE-REVIEW-R1-2026-12-15.md

## Checking

- **Dumb actor:** mechanical_claims.py (the WRK:0000053A
  lane).
- **Portion it takes:** every claim that is a pure
  comparison against live bytes/records, settled per claim
  with an evidence line: file-exists, backup-exists (empty
  backup FAILs), symbol-present, battery-exists/tally,
  claims-source-file, view-row-present, sha256-match,
  staleness, cap-sum, return-not-echo. The register
  inventory: 118 structured mechanical claim units vs 57
  judgment prose units across 11 components. Strict bar:
  anything needing interpretation is NOT a candidate.
  - Claim-sliced dispatch: at generation the packet is
    sliced by claim id; mechanical slices settle by
    script, judgment slices sized to the target seat's
    cap dispatch singly, and the fold reassembles by
    claim id and refuses a fold with a missing slice.
  - Return-not-echo runs at ingest, before any verdict
    fold: an echo parks mechanically as an echo — it can
    never become a verdict, and no seat is re-asked to
    produce what a comparison already settled.
  - Five catalog entries whose cited evidence is
    presence/count/hash only are written as deterministic
    checkers: they answer by script, and only a BAD answer
    opens a question.
  - Grok recheck pre-split: claim sets pass verify_claims
    before a recheck packet is generated (67% of register
    claim units are comparison-typed); Grok receives only
    claims the script cannot settle, with settled claims'
    evidence lines attached. Grok remains never a checker
    seat — this routes his recheck input, not his verdicts.
  - Recurring form: utilization_scan.py section 4
    (DUMB-CHECKER-CANDIDATE) emits FIX rows when a packet's
    claims were not split by the lane, a packet is staged
    over its target seat's cap, or a return carries no
    echo-screen stamp — detection and rows only.
- **Slice that reaches a seat:** the judgment prose units
  only — ballot verdicts and board packet judgment content
  stay judgment by charter. Board tally arithmetic, verdict
  folding, recycler cycle counting, and return
  canonicalization are already script.

SOURCE: DUMB-CHECKER-SPLIT-AUDIT-2026-12-19.md

## Classification

- **Dumb actor:** the read-only staging sweep (phone-home
  pre-drain) and the fixed-rule subset of dispatch-defect
  classification.
- **Portion it takes:** classification of all 141 phone-home
  stagings before the drain spends a call — manifest
  present/absent, packet sha joins its feed file, a return
  already filed under the job id. The drain then spends
  seat calls only on stagings that join clean. For dispatch
  defects, only the fixed-rule subset over the dispatch
  record is classified mechanically.
- **Slice that reaches a seat:** the borderline defect
  calls stay with seats (judgment-adjacent). The sweep
  retires nothing — retirement stays a decision, not a
  comparison.

SOURCE: DUMB-CHECKER-SPLIT-AUDIT-2026-12-19.md

## Filing

- **Dumb actor:** the intake door (work_intake.py), with the
  filing-time exhibit resolution check at its seam.
- **Portion it takes:** every work birth. The intake door
  is the single L4→L3 boundary: one record with owner +
  type at birth, lineage verified by re-fold. Nothing is
  minted anywhere else — the Hub carries the resulting
  record, it does not mint it (RB-4); sender defects file
  through work_intake (RB-8). At filing time the
  resolve_exhibit re-root check runs (the proven function
  moved earlier from assembly time): every cited exhibit
  must resolve under the host root or the filing diverts
  with the unresolved exhibit named — a recycler, not a
  park. Risk: 0% mechanical (path existence + re-root).
- **Slice that reaches a seat:** none of the filing. What
  reaches the board is the item itself, its exhibits
  already proven to resolve.

SOURCE: TOTAL-ARCHITECTURE-REVIEW-R1-2026-12-15.md;
DUMB-CHECKER-SPLIT-AUDIT-2026-12-19.md

## Routing

- **Dumb actor:** hub_queue (graph-dispatcher/hub_queue.py).
- **Portion it takes:** the whole queue and assignment
  machinery. One dispatcher-held queue per work class
  (board, check, feeder, phonehome); the queue of record is
  the append-only event log state/hub-queue/events.jsonl.
  Things don't queue up with a seat — they queue up in the
  hub (Robb, 2026-12-19).
  - **Born unassigned:** enqueue() carries competence as
    fields (work types, exclude_seats, exclude_families,
    pair_group/pair_slot) and refuses any payload or
    competence block naming a seat, by name.
  - **Assignment at lease time:** hub_queue.assign() per
    queued item, birth order — competent (registry seated,
    work type on record, real caller route), live
    (seat-health available, no live claim; no health row
    means unprobed, named and never auto-leased; hard caps
    excluded), least loaded (live hub leases plus a live
    seat-health claim; ties on the leg-timing profile,
    then name). Bounded per pass.
  - **Envelopes at lease time:** transport materializes
    only when a lease lands — phonehome writes the staging
    record for the leased seat; check builds the plan for
    the leased seat; feeder writes the manifest with
    checker_assignment stamped with the leased seat; board
    stages the ballot through webseat_mcp. A lease is
    recorded only after its envelope exists.
  - **Reclaim exactly once:** a lease whose seat goes dark,
    or whose deadline passes uncompleted, returns to the
    hub queue once; completions under a stale epoch are
    refused.
  - **Two-call independence:** pair slots of one check
    never lease to the same seat or the same model family,
    including against a completed sibling.
  - **Panel:** hub_queue.panel() returns the three live
    voter-competent seats by the same ordering, the
    failover order behind them, and the named shortage
    when the bench cannot fill the panel plus two of depth
    (the two-more rule).
  - Before this build, four queues of record were
    seat-addressed at creation, and a dark seat stalled the
    work queued on it. work_cycling remains the backstop
    for the legacy seat-addressed queues; it is no longer
    the mechanism for hub-born work. Battery:
    battery_hub_queue.py 21/21 ALL PASS.
- **Slice that reaches a seat:** only the leased envelope —
  the one item, in its class's transport form, at the
  moment of the lease. No queue, no backlog, and no
  assignment decision ever sits with a seat.

SOURCE: HUB-QUEUE-2026-12-19.md

## Snap-in (seat connection)

- **Dumb actor:** snapin_call.py (grok-feeder) — ONE caller
  for every API seat that speaks the OpenAI-style chat
  shape.
- **Portion it takes:** everything a seat connection has in
  common: manifest-card validation (missing card, garbled
  JSON, missing required field, seat/card mismatch — all
  loud, exit 2, defect named, zero calls burned), oversize
  packet refusal before dispatch (exit 1, ledgered), card
  caps enforced at the seam from the seat's own ledger
  (monthly/daily refusal before dispatch), pacing enforced
  from a state stamp, and the credential path — requests go
  through dynamic_credentials' surrogate for the card's
  connector, restricted to the card's host; the key never
  appears in the stack.
- **Slice a new seat supplies:** only its differing slice —
  one manifest card (seat-manifests/<seat>.json): provider
  {base_url, chat_path, host}, model pin, connector
  credential reference, limits, packet_cap_chars, pacing,
  max_tokens_default. A second seat was proven from a card
  alone, no code change (probe-nim); Cohere's bench route
  was repointed to the plug, the one-off hand-wired
  cohere_call.py retired, and checker gold through the plug
  passed 12/12. Existing per-seat callers are untouched —
  the snap-in is the route for NEW seats.

SOURCE: checker-battery-cohere-20261219/cohere-report.md