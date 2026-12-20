# TOTAL ARCHITECTURE REVIEW R1 — THE CHAIR'S ASSESSMENT — 2026-12-15

**What this file is:** Phoenix's own architecture assessment,
authored by the chair on Robb's order (2026-12-15 10:58 CST,
reframed 11:00–11:01 CST). Each role-bleed suspect claim below
is presented as a **proposal FOR BOARD VOTE** — the board
ratifies, rejects, or reworks each separation on the evidence
shown. This file executes no fixes.

**The independent audit is NOT this file.** The board-run
independent architecture audit (protocol + raw overview
packet) is DEFERRED on Robb's order until **after the system
is in production** — production first, then the independent
audit. When that audit runs, whatever method it uses becomes
the Auditor's standing function in the system, a named
permanent role, not a one-off exercise. The protocol job was
stopped mid-build 2026-12-15; no protocol draft was found on
disk at this filing, and any draft produced stays filed,
unqueued.

**RE-BASED ON THE RESEARCH — Robb's order, 2026-12-15 11:12
CST.** This review no longer rests on the chair's say-so.
Every claim below now carries a RESEARCH BASIS line naming
the 2026-12-14 research finding that sets the standard the
claim is measured against (GAP-LINKAGE-ASSEMBLY-2026-12-14.md
and the best-and-brightest audit, the outside best-practice
comparison of 2026-12-14). The chair's smallest separation
moves are relabeled what they are: the PROPOSED FIXES under
each research-based claim. Result of the re-basing: 12 of 12
claims carry a research basis; 0 are CHAIR-ONLY (RB-10's
placement detail is flagged inside its basis line). Robb's
diagnosis, recorded with the order: last night produced an
evaluation with no plan to act on it — this corrects that.

**The lens (the Hub miss):** the component now named the Hub
was designed as a pure router, but accumulated packet
assembly — gathering, completeness judgment, evidence-ID
assignment, hashing, signing — a role belonging to the
toolshop packager, with judgment belonging to the board.
Settled separation (Robb, 2026-12-15): **the packager builds,
the Hub routes, the board judges.** This review hunts the
same defect everywhere: ROLE BLEED — a component performing
a role that belongs to another named component.

**Method:** for each component in the ratified design, the
designed single role is cited to its source document; the
roles it actually performs today are taken from the code
paths and records, not the documents. Verdicts: CLEAN (one
role), BLEED (extra role named, with its rightful owner),
DORMANT (designed, unbuilt).

---

## 1. Component inventory — 22 components

| # | Component | Designed role (source) | Verdict |
|---|---|---|---|
| 1 | The Hub (toolshop/graph-dispatcher) | Route stamped work to seats by rule; sole deliverer (RULE-ALL-001; charter rename note 2026-12-15) | **BLEED** (RB-1..RB-5, RB-11, RB-12) |
| 2 | Toolshop packager (packet-assembler, draft-assembler) | Assemble packets and drafts: evidence gathering, hashing, manifest (PACKET-COMPOSITION-2026-12-12; PACKET-WHOLENESS-FIND-2026-12-15) | CLEAN — but its role is also performed by four other homes (RB-9) |
| 3 | Board runner / cycle (board_session.py, board-review-cycle cron) | Convene sessions, assemble seat packets as the chair's machinery, collect ballots, tally, record (BOARD-CHARTER §§4–7) | CLEAN |
| 4 | Intake door (work_intake.py) | L4→L3 boundary: one record, owner + type at birth, lineage verified by re-fold (GAP-LINKAGE A6) | CLEAN — bypassed by RB-4, RB-8 |
| 5 | Grok seat route (grok-feeder/caller.py, feeder.py, engine.py) | API transport for Grok legs, ledgered, inside the $10/day cap (charter §1) | **BLEED** (RB-6, RB-7) |
| 6 | Cami seat route (graph-dispatcher/gemini_call.py) | Gemini API transport (charter §1) | CLEAN |
| 7 | Bench route — Elon/Luna callers (grok-feeder/bench_call.py) | Bench transport for Elon and Luna legs (charter §1; RULE-ALL-012) | **BLEED** (RB-6) |
| 8 | Luna seat route (grok-feeder/luna_call.py + station fixture) | Transport to the Luna seat via relay, with the station completeness fixture (LUNA-LADDER-RUNG-EVIDENCE-2026-12-15) | CLEAN (reads caps; does not govern them) |
| 9 | ChatGPT web-seat route (graph-dispatcher/webseat_mcp.py) | Transport wrapper presenting web seats at the plug face, indistinguishable from API seats (charter Amendment 2) | **BLEED** (RB-8) |
| 10 | Flare (toolshop/cloudflare-worker) | Stateless transforms only — hash / sanitize / chunk — as a plug (Flare role boundary, 2026-12-12/13 record) | CLEAN (built; idle in the live path — no caller currently routes work to it) |
| 11 | Plug contract layers (MANIFEST / SIGNAL / CONFORMANCE above MCP) | Contract above transport: digest identity, terminal-signal vocabulary, conformance admission (PLUG-CONTRACT-DRAFT-2026-12-14 §§2–7; GAP-LINKAGE B1–B7) | **DORMANT** in part — SIGNAL and manifest pieces live inside webseat_mcp.py; the §7 conformance suite as a named admission gate is unbuilt |
| 12 | Tracking store (work index + work-graph, canonical home ymfm) | One append-only home per store, fold-verified writes, consumers named (GAP-LINKAGE A5, C5, E5) | CLEAN as a store — writers bypassing its bracket are charged to RB-1/RB-4 |
| 13 | Quality operations (done-gates, tool-first checker, closeout guard) | Quality as its own domain: done-gate adjudication, end-state grading (re-cut; GAP-LINKAGE C10, F3) | **BLEED** (RB-2 — its central gate is adjudicated inside the Hub) |
| 14 | Maintenance operations (Maintenance Actor ACT:0000001C, HR/MF registers) | Own ISA-95 domain; the repair estate re-homed under it unchanged (GAP-LINKAGE A2) | **DORMANT** — domain named in the re-cut; the re-homing is not executed, the estate still sits scattered (register_writer.py lives in the Hub tree) |
| 15 | Inventory operations (component registry / ledgers) | Thin inventory domain: component registry and ledgers with named writer + consumer (GAP-LINKAGE E1) | **BLEED** (RB-11 — housed and executed inside the Hub estate) |
| 16 | Resource Allocation & Status (seat-caps.json, budget) | MESA-11 #1: caps in one home; the external balance holder grants/refuses, the spender never keeps its own books (GAP-LINKAGE A1, C12, D5) | **BLEED** (RB-3, RB-6) — and the designed external holder is **DORMANT** (OCS-ENFORCER-SCOPING already queued) |
| 17 | Labor Management (qualification, bench admission, checker rotation) | MESA-11 #6: who may work which station; RULE-ALL-012 is the enforcement text (GAP-LINKAGE A3) | **BLEED** (RB-12 — the joins execute inside Hub/feeder machinery, no named labor home) |
| 18 | Context assembly (labeled model-external extension) | JIT assembly from identifiers at dispatch, under seat caps (GAP-LINKAGE C3) | **BLEED** (RB-9 — no named home; four ad-hoc assemblers) |
| 19 | Measurement layer | SPC over cycle runs, gauge qualification (MSA), R values (MEASUREMENT-LAYER-SPEC-2026-12-14, ratified as A4) | **DORMANT** in part — spec ratified; the layer is not stood up as a component. Its computations surface as Hub-tree reports (throughput_report.py, utilization.py) and one-off chair roll-ups (FIX-WAVE-MEASUREMENT-2026-12-15) |
| 20 | Falsification composite | The standing falsification function: LPA + chaos + audit programme + IV&V seams (FALSIF-1, FALSIF-2, ratified session 003; FALSIFICATION-FUNCTION-FIND-2026-12-15) | **DORMANT** — the find landed today; the composite is unbuilt, its pieces scattered (compliance audit cron, DMS, the board itself) |
| 21 | Sequential-integration stage | Centralized sequential integration answering the A3 multi-agent risk class (A3 ratified session 003; OQ2-SEQ in ratified_not_yet_fixed) | **DORMANT** — ratified, unbuilt |
| 22 | Dead man's switch / freshness machinery (dead_mans_switch.py) | Watch the watchers' feeds: absence of signal inside its window IS the alarm; expiry resolves to UNKNOWN (GAP-LINKAGE B4, C9, C11) | **BLEED** (RB-10, minor) |

**Counts: 22 components — 7 CLEAN, 10 with BLEED verdicts
(12 suspect claims), 5 DORMANT (plus the OCS holder dormant
inside #16).**

---

## 2. Suspect claims FOR BOARD VOTE

Each claim: the bleed, its research basis, the evidence on
both sides, and the proposed fix (the chair's suggestion). Ballot form per claim: RATIFY the
separation move / REJECT (the bleed is accepted as designed) /
REWORK.

### RB-1 — The Hub assembles the packets it routes (packager role)
- **RESEARCH BASIS:** GAP-LINKAGE C3 (Anthropic JIT context practice, audit diff row 18: assembly is a named, owned function) and B2 (Wasm Component Model world plus OCI runtime config: the host assembles and hands over — the routed component never assembles for itself).
- **Evidence, Hub side:** graph_dispatcher.py `build_manifest`
  (line 3741, ~450 lines: fence completion, evidence fencing,
  manifest derivation, prestage consumption) and `write_charter`
  (line 2677: renders the output contract into the charter,
  assembles the PACKET line) — gathering, completeness
  judgment, and signing, inside the router.
- **Evidence, owner side:** the packager exists for exactly
  this — toolshop/packet-assembler/packet_assembler.py
  (assembly, sha256, registry entry, evidence rendering) and
  toolshop/draft-assembler/draft_assembler.py.
- **Proposed fix (chair's suggestion):** the Hub's manifest/charter assembly calls
  route through the packager; build_manifest/write_charter
  shrink to a routing call. (Build filed separately as a
  pre-production gate — see §3.)

### RB-2 — The Hub adjudicates Done (Quality role)
- **RESEARCH BASIS:** GAP-LINKAGE C10 (tau-bench end-state grading and Inspect AI FAIL_TO_PASS forms: the end state is graded against evidence, not declared by the executor) and F3 (Gerrit subject-bound ballots; in-toto and SLSA subject-digest binding).
- **Evidence, Hub side:** graph_dispatcher.py `wrk_closeout`
  (line 870) and `_chk_done_gate` (line 1158) decide whether a
  subject closes; `_filter_checker_text` (line 1474) filters
  the checker verdicts the closeout consumes.
- **Evidence, owner side:** Quality is its own re-cut domain;
  the closeout guard and tool-first checker
  (tool_first_checker.py, battery_closeout_guard) are its
  named instruments (GAP-LINKAGE F3, D4).
- **Proposed fix (chair's suggestion):** closeout consumes Quality's gate verdict
  as a record; the Hub routes the closeout, it does not
  adjudicate it.

### RB-3 — The Hub enforces the cost caps (Resource Allocation role)
- **RESEARCH BASIS:** GAP-LINKAGE A1, C12, and D5 (telecom Online Charging — Diameter RFC 4006 and 8506, Ericsson Charging at 280+ operators: a separate balance holder grants or refuses before each call; the spender never keeps its own books).
- **Evidence, Hub side:** graph_dispatcher.py `grok_daily_cap`
  (line 2552), `daily_cap_refusal` (line 2570),
  `_inflight_cap_refusal` (line 3492); seat-caps.json lives in
  the Hub's own state/ directory.
- **Evidence, owner side:** GAP-LINKAGE A1/C12/D5 — the holder
  grants or refuses, checked before each call, and is NOT the
  spender or the router; the D5 drill (WRK:00000263) already
  rejected the spender-side form on evidence.
- **Proposed fix (chair's suggestion):** the Hub asks the holder and routes on the
  answer; cap state and refusal logic leave the router when
  the OCS holder lands (OCS-ENFORCER-SCOPING, already queued).

### RB-4 — The Hub creates work (intake role)
- **RESEARCH BASIS:** GAP-LINKAGE A6 and C4 (the Beads record model: one record, owner and type at birth, arriving at the L4 to L3 boundary — work is born at the intake door, nowhere else).
- **Evidence, Hub side:** graph_dispatcher.py
  `attach_survey_task` (line 3558) and `file_survey_rework`
  (line 3639) mint new work records from inside the routing
  cycle; the related named counterexample is drive_step's
  mint_refeed_cap_row (cited in work_intake.py's own header:
  mints a row, no lineage, no consumption).
- **Evidence, owner side:** the intake door is the single
  L4→L3 boundary — work_intake.py, one record with owner +
  type at birth, lineage verified by re-fold (GAP-LINKAGE A6).
- **Proposed fix (chair's suggestion):** survey/rework creation files through
  work_intake like every other birth; the Hub carries the
  resulting record, it does not mint it.

### RB-5 — The Hub watches the seats and keeps the capability ledger (watcher + Labor/Resource roles)
- **RESEARCH BASIS:** GAP-LINKAGE C11 and F5 (Healthchecks plus Prometheus Watchdog, Google SRE burn-rate doctrine: watching is the watcher machinery's job) and F2 (event-sourced ledger, the double-entry form: entries derive from the dispatch record, never hand-kept).
- **Evidence, Hub side:** graph_dispatcher.py
  `_seat_recovery_probes` (line 4265) and
  `_grok_recovery_probe` (line 4323) probe seat health and
  recovery; `_capability_track_pass` (line 4964) and
  `_capability_note` (line 4908) maintain the capability
  ledger; `reconcile_dispatch_records` (line 4473) repairs
  the record the ledger must equal (GAP-LINKAGE F2, INV-6).
- **Evidence, owner side:** watcher health belongs to the
  freshness/watcher machinery (dead man's switch class,
  GAP-LINKAGE C11); the capability ledger is Labor/Resource
  data collection (A3) whose entries must DERIVE from dispatch
  records, never be hand-kept inside the router.
- **Proposed fix (chair's suggestion):** probes move to the watcher machinery;
  ledger entries derive via the outbox form (F2's adopted
  fill) instead of a pass inside the routing cycle.

### RB-6 — Seat callers govern caps and make routing decisions (Resource Allocation + Hub roles)
- **RESEARCH BASIS:** GAP-LINKAGE A1 and C12 (caps are held by the external holder and granted per call) and G2 (the centralized orchestrator-worker evidence, Google study via the scour: assignment is centralized; extra agents sit review-only).
- **Evidence, caller side:** grok-feeder/caller.py
  `_daily_cap_gate` (line 90) — the spender's own caller
  enforces the cap the design says a separate holder keeps;
  grok-feeder/bench_call.py `_resolve_packet_caps` (line 269),
  `seat_packet_cap` (line 316) govern per-seat packet caps,
  and `executable_pair` (line 360) / `refill_slot` (line 405)
  compute checker-pair routing and refills — routing
  decisions inside a transport caller.
- **Evidence, owner side:** caps have one home
  (seat-caps.json, A1) and one enforcer-to-be (the holder);
  routing and failover assignment belong to the Hub under
  RULE-ALL-012's deterministic rotation.
- **Proposed fix (chair's suggestion):** callers carry a granted budget handle and
  an assigned pair; cap resolution and pair computation move
  to the Resource/Hub side of the plug.

### RB-7 — The Grok feeder runs its own wave execution engine (Hub / execution-management role)
- **RESEARCH BASIS:** GAP-LINKAGE G2 and BEST-AND-BRIGHTEST-AUDIT-2026-12-14.md (Meta's Thin Orchestrator; the Anthropic orchestrator-worker pattern: one orchestrator routes, workers execute — a second execution engine is a second router).
- **Evidence, feeder side:** grok-feeder/feeder.py
  `execute_wave` (line 31), `cmd_enqueue` / `cmd_enqueue_batch`
  / `cmd_run_once` / `cmd_resume` — a full enqueue-execute-
  resume engine for Grok bursts; grok-feeder/engine.py
  `_gated_park` (line 64) parks work on gate outcomes.
- **Evidence, owner side:** execution management and delivery
  are the Hub's one designed role (RULE-ALL-001: the
  dispatcher is the sole deliverer to seats); a second engine
  is a second router.
- **Proposed fix (chair's suggestion):** the feeder becomes a transport caller
  behind the Hub; wave enqueue/execute state folds into the
  Hub's dispatch record.

### RB-8 — The web-seat wrapper assembles packets and files work (packager + intake roles)
- **RESEARCH BASIS:** GAP-LINKAGE B1 and B7 with PLUG-CONTRACT-DRAFT-2026-12-14 (MCP is transport only, the contract layers stand above it, OCI digest identity: assembly and wholeness proof are the sender side's work) and A6 (a defect filing is a work birth and belongs at the intake boundary).
- **Evidence, wrapper side:** webseat_mcp.py
  `build_packet_set` (line 241), `verify_packet_set`
  (line 459), `packet_set_proof` (line 427) — the transport
  wrapper assembles declared packet sets and computes their
  wholeness proofs; `_file_sender_defect` (line 708) files
  defect work from inside the wrapper.
- **Evidence, owner side:** Amendment 2 seats the wrapper as
  TRANSPORT at the plug face; assembly and wholeness proof
  are the packager's sender-side obligation
  (PACKET-WHOLENESS-FIND-2026-12-15: wholeness is the sender's
  engineering, discharged before issue); defect filing is a
  work birth and belongs to the intake door.
- **Proposed fix (chair's suggestion):** the wrapper receives proven sets from
  the packager and drives them; sender defects file through
  work_intake.

### RB-9 — Context assembly has no home: four assemblers implement it ad hoc (unhoused extension)
- **RESEARCH BASIS:** GAP-LINKAGE C3 (context assembly carried as a labeled model-external extension on Anthropic JIT practice: identifiers in context, assembled at dispatch — a label with no house is how the Hub miss happened).
- **Evidence:** the C3 extension (JIT assembly from
  identifiers, under seat caps) is implemented four times —
  graph_dispatcher.py build_manifest/write_charter,
  grok-feeder/assembler.py `assemble` (line 630: span dedupe,
  truncation, bound-evidence manifest),
  webseat_mcp.py build_packet_set, and the toolshop
  packet-assembler itself — with no component owning the
  extension's contract (caps, dedupe, truncation rules differ
  per home; seat-caps are consulted by bench_call, not by an
  assembly owner).
- **Evidence, owner side:** GAP-LINKAGE C3 carries context
  assembly as a labeled extension — a label with no house is
  how the Hub miss happened.
- **Proposed fix (chair's suggestion):** name the packager as the extension's
  single home; the other three call it.

### RB-10 — The dead man's switch renders the compliance audit's verdict (audit role, minor)
- **RESEARCH BASIS:** GAP-LINKAGE F5 (freshness semantics — etcd lease expiry plus Prometheus staleness, diff rows 10 and 12: the verdict over a feed is the audit's, whose exit over expired evidence is cannot-determine). Caveat: the research covers verdict ownership by the audit; the switch-exports-state-only placement is the chair's direct application of that principle.
- **Evidence, switch side:** dead_mans_switch.py
  `compliance_audit_verdict` (line 245) computes the audit's
  UNKNOWN-feed-expired verdict inside the freshness switch.
- **Evidence, owner side:** the switch's designed output is
  feed state (evaluate, line 203); the verdict over that
  state is the compliance audit's judgment to render
  (the audit cron's step 0.5 consumes it today).
- **Proposed fix (chair's suggestion):** the switch exports feed state only; the
  audit renders its own verdict from it.

### RB-11 — Inventory/registry functions live inside the Hub estate (Inventory role)
- **RESEARCH BASIS:** GAP-LINKAGE E1 (Bazel declared-output discipline and the RULE-ALL-009 and 011 registration law: every state file carries a registered writer and a named consumer) and A5 (definition stores: one canonical home each, consumers named per store).
- **Evidence, Hub side:** graph-dispatcher tree houses
  component_ledger.py, component_atoms.py, component_survey.py,
  seat_registry.py, register_writer.py; GAP-LINKAGE E1 records
  component-ledger.jsonl and component-atom-ledger.jsonl as
  orphan state files (refs=[] — no named consumer).
- **Evidence, owner side:** Inventory is its own re-cut
  domain; E1's adopted fill gives every state file a
  registered writer and a named consumer, or a retirement row.
- **Proposed fix (chair's suggestion):** the registry/ledger modules re-home
  under Inventory with the E1 registration applied; the Hub
  consumes the registry, it does not keep it.

### RB-12 — Labor-management joins execute inside Hub/feeder machinery (Labor role)
- **RESEARCH BASIS:** GAP-LINKAGE A3 (MESA-11 function 6, labor management: the capability track plus the bench-admission record are its data collection, and its truth test requires every assignment reproducible from the labor record alone).
- **Evidence:** RULE-ALL-012's own machinery note names the
  enforcement estate: "toolshop/graph-dispatcher/failover.py
  + phoenix_build.route_for + graph_dispatcher gates" —
  qualification joins, checker rotation, and builder/checker
  barring all execute inside the router's tree, and
  bench_call.py computes the pairs (RB-6).
- **Evidence, owner side:** GAP-LINKAGE A3 names labor
  management as a re-cut function whose data collection is
  the capability track + bench-admission record; the A3 truth
  test requires every assignment reproducible from the labor
  record alone — impossible while the joins live as code
  paths inside three other components.
- **Proposed fix (chair's suggestion):** the labor record becomes a named store
  (definitions home, A5 bracket); failover/bench code reads
  it and records each assignment against it.

---

## 3. Pre-production gate (directed build, not a ballot question)

Separate from RB-1's vote: Robb directed (2026-12-15 11:03
CST) that the Hub separation itself — getting the thinking
(packet assembly) out of the Hub — be added as work items
that get done **before the system goes into production**.
Filed as its own build row (see the cycle state's production
blocker record): move packet assembly out of the Hub's code
into the toolshop packager; the Hub routes only. No
production start until that item is Done and tested.

## 4. What this assessment does not do

No fixes are executed here. Ratified separations become fix
work under the cycle's step 4, executed by Phoenix inside the
stopped period, each with battery cases and a bench check.
The deferred independent audit (§header) is untouched by
anything in this file.