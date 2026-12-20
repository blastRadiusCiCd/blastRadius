# BOARD CHARTER — 2026-12-14

**Authority:** Robb's order, 2026-12-14 22:48 CST. All PBI production is
STOPPED. The system's self-watching mechanisms (kicker, drain-alert,
dead-state census, Grok hourly eval) watch the work but cannot know
when they themselves are broken, and cannot recommend their own
repair. Robb's ruling: a regular INDEPENDENT board reviews the system,
argues, votes, plans, ratifies, and fixes immediately — refine, test,
refine, test, until nothing is left. PBI completion is explicitly
deprioritized; months is acceptable. The product now is a system that
works.

**Filed as work:** this charter's build row is filed via work_intake
(owner phoenix) before the charter was written; the WRK id is recorded
in BOARD-CYCLE-STATE.json.

## 1. Composition

Four voting seats. Three ride proven API transport; the fourth
(ChatGPT) is a web seat, seated by Amendment 1 (2026-12-14 23:49
CST) and riding the web-seat MCP wrapper (Amendment 2) — at the
plug face, the board machinery cannot tell a web seat from an API
seat. Luna's board seat was removed by Amendment 3 (2026-12-15
00:33 CST); her bench/checker roles are untouched by that
amendment.

| Seat | Transport | Standing role on the board |
|---|---|---|
| Grok | grok-feeder/caller.py `call_grok` (xAI API, ledgered, $10/day cap) | Foundation challenger |
| Cami | graph-dispatcher/gemini_call.py (Gemini API) | Voting seat |
| Elon | grok-feeder/bench_call.py `call_bench("elon")` (Groq API) | Voting seat |
| ChatGPT | Web seat (chatgpt.com, Go plan) via the web-seat MCP wrapper | Voting seat (Amendment 1) |

**Phoenix chairs and authors. Phoenix does NOT vote.** The design
under review is substantially Phoenix's; a designer grading its own
design is the failure this board exists to end. Phoenix also never
verdicts its own builds (standing rule, unchanged).

## 2. Jurisdiction

The board reviews **system DESIGN and failure classes** — the
architecture, the mechanisms, the interconnects, the watchers, the
rules — never individual builds. Build verdicts stay with the bench
(Cami/Elon/Luna two-call checks under RULE-ALL-002). A board finding
about a single build is out of order unless it names the design class
that produced it.

In scope, by name: work creation (intake), work movement (dispatcher,
drains, courier paths), truth-checking (bench, tool-first gates,
done-gates), the watchers themselves (kicker, drain-alert, census,
Grok eval, this board), the indexes and their folds, component chains
and interconnects, the rules index and its enforcement, and the
deletion list (what the current system carries that the design says
must go).

## 3. The board view

The board judges from ONE view, assembled before each session:
`BOARD-VIEW-2026-12-14.md` in this directory (refreshed per session),
plus per-seat packets derived from it. The view carries: stuck points,
the work index state, component chains, interconnects, watcher health
evidence, the failure-class register, and the current design draft.
A seat that judges from anything else (memory, prior sessions' prose)
is out of order; ballots cite view sections or draft sections.

## 4. Argument protocol (per session)

1. **Independent review.** Each seat receives its packet (the view +
   the design draft + the session's open questions) and files,
   independently and without seeing the others: objections (each
   naming the design element and the failure it predicts or repeats),
   proposals (each naming the change and the evidence for it), and a
   foundation statement (HOLDS / FAILS with reasons) from Grok.
2. **Rebuttal round.** Each seat receives ALL round-1 objections and
   proposals and must answer the strongest objection against its own
   position, and may revise its ballot. Silence on the strongest
   objection is recorded as a concession.
3. **Vote.** Each seat votes per recommendation: RATIFY / REJECT /
   REWORK, with its reasons bound to the ballot.

Ballots are recorded verbatim in the session record. No ballot is
edited after filing; a changed mind is a new ballot in the rebuttal
round, and both stand.

## 5. Voting rule

- A recommendation is **RATIFIED at 3 of 4** seats voting RATIFY after
  the rebuttal round (Amendment 3 tally translation: 3 of 4 restores
  the at-most-one-dissent property on the four-seat roster;
  Amendment 1's 4 of 5 governed the five-seat roster).
- **Grok foundation exception (cycle-to-truth doctrine):** a Grok
  verdict of FOUNDATION FAILS on a recommendation cannot be outvoted.
  It must be answered with evidence, or the recommendation is
  reworked and re-voted in a later session. A 3–1 ratification with
  Grok's 1 being a foundation objection is NOT ratified; it is
  CARRIED-UNDER-OBJECTION, and the objection rides in the cycle state
  until answered.
- Any result short of 3 RATIFY — a split, a tie, or a shortfall of
  ballots — is REWORK by default (no-ratification = REWORK).
- Phoenix executes ratified items immediately (see §7) and reports
  execution evidence back to the next session. Phoenix may not execute
  a non-ratified design change except emergency repair of a live
  defect, which is then reported to the next session as a fait
  accompli requiring retroactive ratification.

## 6. The cycle (state machine)

```
STOPPED → BOARD REVIEW → PLAN → RATIFY → FIX → TEST
        → (board votes tests viable) → ONE-HOUR WORK WINDOW
        → STOP → BOARD REVIEW → …
```

- One convening = one board session. Convening is event-driven
  (Amendment 4): a session that ends with votable items still in
  the queue triggers the next convening immediately; the hourly
  `board-review-cycle` cron remains as watchdog/backstop only —
  it catches a stalled chain, it is not the pacemaker.
- **STOPPED** is the default state. Production (the PBI kicker) stays
  disabled except inside a work window.
- **BOARD REVIEW:** the session runs §§4–5 against the current view
  and design draft.
- **PLAN / RATIFY:** Phoenix authors the fix plan from the session's
  proposals; the vote ratifies or reworks it.
- **FIX:** Phoenix executes ratified fixes immediately, inside the
  stopped period. Fixes land with battery cases (the regression
  suite) and a bench check where the fix touches machinery.
- **TEST:** the fixed system's tests run; results go into the view.
- **Work window:** opens ONLY on a recorded session vote that the
  tests are viable (3 of 4, same rule; a Grok foundation objection
  against viability blocks the window). The window is exactly one
  hour of production, executed by Phoenix main re-enabling the
  kicker and disabling it at the hour's end. The cycle cron never
  flips the kicker itself; it hands the vote to main (see the cron
  body's handoff step).
- After the window: STOP, and the next session reviews what the
  window's evidence shows.

## 7. Phoenix's duties

Author the design draft and every fix plan; assemble the board view;
run the sessions; execute ratified fixes at once; keep the cycle
state file current; report outcomes to Robb at the reporting level he
set (% at milestones, blockers Phoenix cannot clear) — never narrate
routine sessions. Phoenix does not vote, does not soften a ballot,
does not present a carried-under-objection item as ratified.

## 8. "Nothing is left" — the termination test

The board process ends when **two consecutive full sessions** produce
findings lists empty of design-class items (build-level nits and
already-ratified execution backlog do not count). At that point
Phoenix reports the board's own verdict to Robb and the system
returns to ordinary operation under the ratified design, with the
board re-convening on Robb's order or on a watcher-alarm class the
design names. Until then: refine, test, refine, test.

## 9. Costs

Board legs route free seats first (Cami and Elon are free-tier
API). Grok legs are ledgered like any Grok call inside the existing
$10.00/day cap — the cap file does not move for the board. Session
cost (Grok dollars) is recorded in every session record. If the cap
is reached, Grok's seat is recorded CAP-REACHED for that session and
the session proceeds with the remaining seats; a foundation statement cannot
be manufactured by another seat — the session's Grok-dependent items
carry to the next session.

## 10. What this charter is not

Not a new gate on builds (the bench keeps those). Not a report
stream for Robb (sessions are machinery; only milestones and
unclearable blockers surface). Not Phoenix reviewing itself with
extra steps — the seats are independent transports, ballots are
verbatim, and the chair holds no vote.

## Amendment 1 — ChatGPT seated (2026-12-14 23:49 CST)

**Authority:** Robb's direct order, 2026-12-14 23:49 CST, verbatim:
"Then we keep Elon and we add ChatGPT as a fourth board member"
(fourth named seat besides the chair's count of the original
voting four minus none — Elon stays; ChatGPT is an ADDITIONAL
voting member, the fifth voting seat. Phoenix chairs and never
votes, unchanged.)

- §1 composition is amended: the voting seats are Grok, Cami,
  Elon, Luna, ChatGPT.
- **Tally translation (the chair's, recorded as such, for board
  confirmation at its next session):** RATIFIED at **4 of 5**,
  preserving the at-most-one-dissent property of the former 3 of
  4. The Grok FOUNDATION FAILS veto is unchanged — it cannot be
  outvoted at any count and still lands as
  CARRIED-UNDER-OBJECTION. Any result short of ratification is
  REWORK. §5, §6 (work-window vote), and §9 are read under this
  translation.
- No other charter clause is altered by this amendment.

## Amendment 2 — Web-seat transport: the MCP wrapper (2026-12-14 23:50 CST)

**Authority:** Robb's direction, 2026-12-14 23:50 CST: the web
seats are to be driven through MCP, wrapped so it is seamless.

- Web seats (ChatGPT today; Kimmy, Tom, Pilot, Mistral, Opus when
  their turns come) are driven through a generic MCP server that
  wraps the browser-driven chat interaction and exposes each seat
  through the same plug face the API seats present: packet issue
  and ballot collection as MCP tool calls, in the plug contract's
  schema vocabulary.
- Terminal signals ride the contract's SIGNAL layer above the
  transport (DONE / FAILED / CANNOT-DETERMINE as structured
  result content). MCP's in-band `isError` is a transport-level
  protocol flag only and does NOT substitute for the SIGNAL
  layer; the Ether holds that seam, per the ratified named
  hybrid (session #1, PLUGS).
- At the plug face, the board machinery cannot tell an API seat
  from a web seat: same call shape, same ballot persistence
  (graph-dispatcher/state/board-sessions/), same strict VOTE-line
  parsing. A malformed web-seat return is recorded as a
  ballot-form defect, never silently reformatted.
- Driver classes inside the wrapper: seats with ymfm Playwright
  sessions are driven by the ymfm web-seat runner (WRK:000001C9
  machinery); phone-home seats (gpt-web — its login lives on the
  phone by the system's own 2026-12-13 design) are driven
  through the device-browser executor, with the wrapper staging
  the packet and collecting the return under the same signal
  discipline.

## Amendment 3 — Luna removed from the board (2026-12-15 00:33 CST)

**Authority:** Robb's direct order, 2026-12-15 00:33 CST, verbatim:
"We need to cut her. We need to cut her from the board now."

- §1 composition is amended: Luna's BOARD voting seat is removed.
  The voting seats are Grok, Cami, Elon, ChatGPT. This amendment
  reaches the board seat ONLY: Luna's bench/checker roles
  (seat-caps, checker rotation, dispatcher legs) are NOT touched
  by this order and stand unchanged.
- **Evidence of record:** session #1's own ballot timestamps —
  Luna's round-1 ballot landed last (~23:34:17 CST, 2026-12-14),
  and her round-2 ballot landed at 23:41:11 CST against the rest
  of the pack at ~23:34:40 CST. Her slowness is a chronic measured
  pattern across the system's legs, not one frame.
- **Chair's note of record:** her slowness costs latency inside an
  hourly cycle, not correctness; her session #1 ballots were sound
  and self-corrected in round 2. The cut is the seat owner's
  decision on a chronic speed record, recorded as such.
- **Tally translation (the chair's, recorded as such, for board
  confirmation at its next session):** RATIFIED at **3 of 4**,
  restoring the at-most-one-dissent property on the four-seat
  roster. The Grok FOUNDATION FAILS veto is unchanged — it cannot
  be outvoted at any count and still lands as
  CARRIED-UNDER-OBJECTION. Any result short of ratification is
  REWORK. §5, §6 (work-window vote), and §9 are read under this
  translation.
- **Open item, explicitly undecided:** Robb remarked on
  2026-12-15 00:33 CST that the Oracle machine Luna runs on may
  need to be used for something else. That remark is noted here
  only — it is NOT decided and NOT acted on by this amendment.
- No other charter clause is altered by this amendment.

## Amendment 4 — Event-driven cadence (2026-12-15 00:43 CST)

**Authority:** Robb's direct order, 2026-12-15 00:43 CST, verbatim:
"It doesn't need to move once an hour. We need to be actively
making finding when no votes are left and we need to be starting
again."

- §6 is amended: the board's pace is set by its QUEUE, not the
  clock. When a session ends with no votes left to take and
  votable items remain in the queue (the current view's open
  votable items / agenda remainder, carried in the cycle state's
  votable_queue), the next session convenes immediately. The
  chair's machinery chains sessions on queue state under a named
  safety bound: the chain stops on (a) no votable items
  remaining, (b) a Grok FOUNDATION FAILS outstanding, (c) a
  session that produces zero ballots, or (d) the chain-length
  cap recorded in the cycle state (cadence.chain_max_sessions).
  Every convening decision (fired / idled / bound-hit) is logged
  with timestamps in the runner's convening log.
- The hourly `board-review-cycle` cron remains as watchdog /
  backstop only: it catches a stalled chain and convenes a
  session if the queue is non-empty and no session has run. It
  is no longer the pacemaker.
- **Chair's note:** session mechanics (§§4–5), the tally rule,
  and the production work-window rules (§6: the window is
  exactly one hour of production, opens only on the recorded
  viability vote, and is executed by Phoenix main) are unchanged
  by this amendment. Only the convening cadence changes.
- The same words are filed as Robb's proposal P4
  (ROBB-PROPOSALS-TO-BOARD-2026-12-15.md) so the board may
  ratify the cadence as its own procedure.
- No other charter clause is altered by this amendment.

## Amendment 5 — Tally on cast ballots; Grok mandatory (2026-12-15 10:36 CST)

**Authority:** Robb's direct order, 2026-12-15 10:36 CST, verbatim:
"Since we have more board members, if there's an absent voter,
can we just count the ones we have? Unless Grok isn't there."

- §5's tally rule is amended, PROSPECTIVE ONLY: a session's
  items tally on the ballots CAST. Ratification requires a
  majority of cast ballots, with at least 2 ballots cast, and
  Grok MUST be among the casting seats. If Grok casts no
  ballot, no item ratifies: the item does not tally to a
  verdict (recorded NO-TALLY-GROK-ABSENT) and remains pending
  for a later session.
- A tie among cast ballots is NOT a ratification; an item
  tallied short of ratification is REWORK, as before.
- Grok's FOUNDATION FAILS remains un-outvotable at any count
  and still lands as CARRIED-UNDER-OBJECTION. Unchanged.
- This amendment SUPERSEDES Amendment 3's tally translation
  (RATIFIED at 3 of 4). Amendment 3's removal of Luna's board
  seat is untouched; only its tally threshold is replaced.
- Session 004's recorded tallies are NOT recomputed, and no
  earlier session's tally is reopened. The amendment governs
  future sessions only.
- No other charter clause is altered by this amendment.

## Amendment 6 — ChatGPT's voting seat suspended until the phone-home leg works (2026-12-16 03:07 CST)

**Authority:** Robb's direct order, 2026-12-16 03:07 CST, verbatim:
"Let's get rid of ChatGPT right now as a voter. Until we get it
working." (Filed as WRK:000002CB.)

- §1 composition is amended: ChatGPT's BOARD voting seat is
  SUSPENDED, effective immediately. The voting seats are Grok,
  Cami, Elon. This amendment reaches the board voting seat
  ONLY: the phone-home machinery work (WRK:000002CA, the
  ChatGPT window keepalive) continues, and nothing in this
  amendment closes or deprecates the ChatGPT seat itself.
- **Evidence of record:** the runner's per-ballot timing
  sidecars for sessions 006 and 007 — the chatgpt leg hit the
  full 900-second transport timeout in BOTH rounds of BOTH
  sessions (outcome transport-error, no ballot), while grok
  returned in 24–43 seconds, cami in ~20 seconds, and elon in
  ~1–2 minutes. Thirty of each session's ~35 minutes were the
  two dead chatgpt timeouts. The pattern repeated in the
  interrupted session-008 attempt of 2026-12-16 ~02:58 CST
  (archived, failed-s008-attempt-2026-12-16-0258).
- **Return condition:** the seat is restored when the
  WRK:000002CA done-gate is met — a ChatGPT phone-home leg
  executes in-window and returns a ballot with no
  executor-timeout recorded. Until then the runner does not
  issue packets to the chatgpt seat.
- **Tally:** Amendment 5 governs unchanged — items tally on
  ballots CAST; ratification requires a majority of cast, at
  least 2 cast, and Grok among the casters; a Grok FOUNDATION
  FAILS remains un-outvotable and lands as
  CARRIED-UNDER-OBJECTION.
- **Prospective only:** sessions 001–007 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 7 — ChatGPT removed from the board (2026-12-16 03:53 CST)

**Authority:** Robb's direct order, 2026-12-16 03:53 CST, verbatim:
"Chat gpt in fine condition needs to be removed he's off the
board for now." Board composition is Robb's decision class
(RULE-PHX-017); no board vote is required or taken.

- §1 composition is amended: ChatGPT's board seat is REMOVED,
  effective immediately. The board seats are Grok, Cami, Elon.
  This is a removal, not a suspension: no return condition is
  in force.
- **Amendment 6 is SUPERSEDED.** Its suspension of the seat
  and its return condition — the WRK:000002CA done-gate — are
  closed and of no further effect. WRK:000002CB, which filed
  the suspension, is superseded by this amendment.
- **Reinstatement:** ChatGPT returns to the board only on
  Robb's direct order. No machinery milestone, keepalive
  result, or board vote reinstates the seat.
- **Consequential records:** the runner's fallback seat set
  no longer names the chatgpt seat, so no code path can seat
  it even against a reverted cycle state. WRK:000002CA (the
  ChatGPT window keepalive) is PARKED: its purpose was the
  return condition, which no longer exists; its mechanism
  build record (SWARM-WRK000002CA-2026-12-16.md) stands as
  built work, and nothing is deleted.
- **Tally:** Amendment 5 governs unchanged — items tally on
  ballots CAST; ratification requires a majority of cast, at
  least 2 cast, and Grok among the casters; a Grok FOUNDATION
  FAILS remains un-outvotable and lands as
  CARRIED-UNDER-OBJECTION.
- **Prospective only:** sessions 001–009 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 8 — ChatGPT designated board backup seat and grunt worker (2026-12-16 ~06:30 CST)

**Authority:** Robb's direct order, 2026-12-16 ~06:30 CST,
verbatim: "Gpt is board backup seat and grunt worker." Board
composition is Robb's decision class (RULE-PHX-017); no board
vote is required or taken. Record: GPT-BACKUP-SEAT-2026-12-16.md.

- **Scope over Amendment 7:** this amendment SUPERSEDES
  Amendment 7's removal IN THE BACKUP SCOPE ONLY. ChatGPT
  (gpt-web) does NOT return as a primary seat: the primary
  seats remain Grok, Cami, Elon, and Amendment 7 stands in
  full for primary standing. Reinstatement to a primary seat
  still requires Robb's direct order.
- **(a) Board backup seat — held ballot, quorum release.**
  At every sitting the runner issues gpt-web the same packet
  sets as the primary seats, both rounds, by the phone-home
  route (the runner stages its sets into
  state/webseat-phonehome/pending/ and collects its returns
  from state/webseat-phonehome/returns/). Its ballots are
  parsed and HELD out of the tally. Release is per item,
  after both rounds: if the primary cast count for an item
  falls below the Amendment 5 minimum — fewer than 2 primary
  ballots cast, or Grok not among the primary casters — the
  held ballot ENTERS the tally for that item. If the primary
  cast meets the Amendment 5 minimum, the held ballot never
  enters and is recorded as held.
- **Grok's presence is not substitutable.** A released backup
  ballot does not cure Grok's absence: with Grok not among
  the casters the item remains NO-TALLY-GROK-ABSENT under
  Amendment 5, exactly as if the backup had not cast.
- **Foundation objections.** A foundation objection carried
  on a backup ballot that ENTERS the tally for an item lands
  as CARRIED-UNDER-OBJECTION with the same un-outvotable
  weight as a primary seat's foundation FAILS. An objection
  on a ballot that stays held has no tally effect.
- **(b) Grunt worker.** gpt-web is standing bench labor:
  checker calls, routine verification, and record work via
  the phone-home route. This formalizes the manual routing in
  force since Robb's 2026-12-16 05:01 CST order. Grunt work
  carries no board standing: a grunt verdict is a bench
  verdict, never a board ballot, and is never tallied.
- **Tally:** Amendment 5 governs the primary tally
  unchanged; the quorum release above is the only addition.
- **The BACKUP-SEAT-ROUTE board item is NOT discharged by
  this amendment.** That item remains the vote on installing
  the keepalive/drainer mechanism (the HARDEN-GPT landing
  steps); this amendment designates the seat's role, which
  the runner implements through the phone-home staging path
  directly.
- **Prospective only:** sessions 001–012 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 9 — Mistral designated board backup seat #2 (2026-12-16 ~06:54 CST)

**Authority:** Robb's direct order, 2026-12-16 ~06:54 CST,
verbatim: "We need to get another backup voting seat up
now." Board composition is Robb's decision class
(RULE-PHX-017); no board vote is required or taken. The
chair's seat choice, from verified state: mistral-web is
the only seat both voter-capable (a standing checker seat)
and reachable now — her runner profile exists on ymfm.
kimi-web is parked as a board matter by Robb's standing
order and is not eligible; tom-web's session is mid-capture
for the web-executor fixture, a different role. Record:
MISTRAL-BACKUP-SEAT-2026-12-16.md.

- **Designation:** Mistral (board id "mistral", web seat
  mistral-web) is designated BOARD BACKUP SEAT #2, alongside
  ChatGPT (backup seat #1, Amendment 8). Mistral does NOT
  become a primary seat: the primary seats remain Grok,
  Cami, Elon. A backup seat's return to a primary seat
  requires Robb's direct order.
- **Held ballots, quorum release — two backups.** At every
  sitting the runner issues mistral-web the same packet
  sets as the primary seats, both rounds, by the webseat
  route (webseat_mcp's ymfm_runner driver, BOARD_TO_WEB
  mistral → mistral-web; the web-seat runner on ymfm
  services her stored profile). Her ballots are parsed and
  HELD out of the tally in the same held pool as ChatGPT's.
  Release is per item, after both rounds, under the
  Amendment 5 minimum, generalized for two backups:
  - Primary cast meets the minimum (≥2 cast with Grok
    among the casters): NO backup ballot enters.
  - Grok among the casters but the primary cast short of
    the minimum: release only as many backup ballots as
    the shortfall needs, in the deterministic order
    chatgpt first, then mistral, among the backups that
    cast on the item; the rest stay held.
  - Grok not among the casters: every backup ballot cast
    on the item is released into the item's votes — and
    the item still tallies NO-TALLY-GROK-ABSENT (below).
- **Grok's presence is not substitutable.** No released
  backup ballot, and no combination of them, cures Grok's
  absence: with Grok not among the casters the item remains
  NO-TALLY-GROK-ABSENT under Amendment 5, exactly as if
  the backups had not cast.
- **Foundation objections.** A foundation objection carried
  on a backup ballot that ENTERS the tally for an item
  lands as CARRIED-UNDER-OBJECTION with the same
  un-outvotable weight as a primary seat's foundation
  FAILS — per released ballot: an objection on a ballot
  that stays held, including a second backup's ballot held
  while the first backup's was released, has no tally
  effect.
- **Rebuttal information:** in queue/session-1 mode each
  backup seat's round-2 set carries its own round-1 ballot
  first, then the primaries' — the backups never receive
  each other's ballots, and the primaries never receive
  either backup's.
- **Session state at enactment (named, not hidden):** her
  ymfm runner profile exists but is SIGNED OUT at enactment
  (a separate track is capturing her session with Robb at
  the laptop). Until her session lands, her issued legs
  return no ballot and she casts nothing — a sitting
  proceeds on the primaries plus ChatGPT's held ballot, and
  her non-return is recorded like any seat's. Her owed
  bench work (the C6 confirmation and the hardened round)
  is unchanged and separately owed; this amendment adds the
  board-backup role and does not discharge or alter the
  bench debt. Her standing checker role is likewise
  unchanged: checker verdicts are bench verdicts, never
  board ballots.
- **Tally:** Amendment 5 governs the primary tally
  unchanged; `ballots_cast` counts PRIMARY ballots only —
  neither backup creates a sitting's quorum by itself.
- **The BACKUP-SEAT-ROUTE board item is NOT discharged by
  this amendment.** That item remains the vote on the
  ChatGPT keepalive/drainer mechanism; mistral's route is
  the standing web-seat runner, no new mechanism.
- **Prospective only:** sessions 001–012 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 10 — Luna designated board backup seat #3 (2026-12-16 07:04 CST)

**Authority:** Robb's direct order, 2026-12-16 07:04 CST,
verbatim: "Backup voter. Implement" — given of Luna in
direct sequence: the chair had just stated that Luna holds
no vote (removed from the board by Amendment 3, bench
standing only), and Robb designated her a backup voter and
ordered the enactment. Board composition is Robb's
decision class (RULE-PHX-017); no board vote is required
or taken. Record: LUNA-BACKUP-SEAT-2026-12-16.md.

- **Scope over Amendment 3:** this amendment SUPERSEDES
  Amendment 3's removal of Luna IN THE BACKUP SCOPE ONLY.
  Luna does NOT return as a primary seat: the primary
  seats remain Grok, Cami, Elon, and Amendment 3 stands
  in full for primary standing. Reinstatement to a primary
  seat still requires Robb's direct order. Her
  bench/checker standing — which Amendment 3 never touched
  — is likewise untouched by this amendment.
- **Designation:** Luna (board id "luna"; the Qwen2.5-7B
  seat on Robb's Oracle Cloud VM, reached by her
  registered API job-relay caller) is designated BOARD
  BACKUP SEAT #3, after ChatGPT (backup seat #1,
  Amendment 8) and Mistral (backup seat #2, Amendment 9).
- **Held ballots, quorum release — three backups.** At
  every sitting the runner issues Luna the same packet
  sets as the primary seats, both rounds, by her standing
  registered route (the board runner's bench lane →
  bench_call → the luna_call job relay), the sets packed
  to her standing 11,000-char packet cap. Her ballots are
  parsed and HELD out of the tally in the same held pool
  as the other backups'. Release is per item, after both
  rounds, under the Amendment 5 minimum, generalized for
  three backups:
  - Primary cast meets the minimum (≥2 cast with Grok
    among the casters): NO backup ballot enters.
  - Grok among the casters but the primary cast short of
    the minimum: release only as many backup ballots as
    the shortfall needs, in the deterministic order
    chatgpt first, then mistral, then luna, among the
    backups that cast on the item; the rest stay held.
  - Grok not among the casters: every backup ballot cast
    on the item is released into the item's votes — and
    the item still tallies NO-TALLY-GROK-ABSENT (below).
- **Grok's presence is not substitutable.** No released
  backup ballot, and no combination of them, cures Grok's
  absence: with Grok not among the casters the item
  remains NO-TALLY-GROK-ABSENT under Amendment 5, exactly
  as if the backups had not cast.
- **Foundation objections.** A foundation objection
  carried on a backup ballot that ENTERS the tally for an
  item lands as CARRIED-UNDER-OBJECTION with the same
  un-outvotable weight as a primary seat's foundation
  FAILS — per released ballot: an objection on a ballot
  that stays held, including a later backup's ballot held
  while an earlier backup's was released, has no tally
  effect.
- **Rebuttal information:** in queue/session-1 mode each
  backup seat's round-2 set carries its own round-1 ballot
  first, then the primaries' — the backups never receive
  each other's ballots, and the primaries never receive
  any backup's.
- **Route state at enactment (named, not hidden):** Luna
  is an API seat with live bench plumbing — no session
  capture is needed or possible; her caller has been
  registered since 2026-12-09 (WRK:00000162). Her route
  was proven at enactment with a marked test ballot on a
  pending item plus a gold-sample set through her own
  route (scores in the enactment record). Named
  operational limit: her 11,000-char cap and her
  self-hosted decode speed make her sets the most
  packet-split and her ballot the slowest in the pool;
  the same assembly and part-delivery machinery governs
  her sets, and a non-return is recorded like any seat's.
- **Tally:** Amendment 5 governs the primary tally
  unchanged; `ballots_cast` counts PRIMARY ballots only —
  no backup creates a sitting's quorum by itself.
- **The BACKUP-SEAT-ROUTE board item is NOT discharged
  by this amendment.** That item remains the vote on the
  ChatGPT keepalive/drainer mechanism; Luna's route is
  her standing registered caller, no new mechanism.
- **Prospective only:** sessions 001–012 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 11 — Flare designated board backup seat #4 (2026-12-16 07:21 CST)

**Authority:** Robb's direct order, 2026-12-16 07:21 CST,
verbatim: "Designate Flare as backup voter #4" — given
with the seat test's limits in front of him (the chair
presented the scores and all three limits named below
before he decided). Board composition is Robb's decision
class (RULE-PHX-017); no board vote is required or taken.
Record: FLARE-BACKUP-SEAT-2026-12-16.md. Seat test of
record: FLARE-SEAT-TEST-2026-12-16.md.

- **Designation:** Flare (board id "flare"; the Cloudflare
  Workers AI lane, reached through the custom.cloudflare
  connector's registered API) is designated BOARD BACKUP
  SEAT #4, after ChatGPT (backup seat #1, Amendment 8),
  Mistral (backup seat #2, Amendment 9), and Luna (backup
  seat #3, Amendment 10). Flare does NOT become a primary
  seat: the primary seats remain Grok, Cami, Elon. A
  backup seat's return to a primary seat requires Robb's
  direct order.
- **Model pin:** the seat's model is pinned to
  **@cf/openai/gpt-oss-120b** — the model the seat test
  ran (gold 12/12; marked test ballot PASS both rounds;
  455.69 measured neurons for the whole test). The pin is
  part of the designation: a model change re-opens seat
  testing before the changed model may cast a board
  ballot.
- **Held ballots, quorum release — four backups.** At
  every sitting the runner issues Flare the same packet
  sets as the primary seats, both rounds, by her standing
  registered route (the board runner's bench lane →
  bench_call → the flare_call caller, the Workers AI run
  endpoint), the sets packed to her 60,000-char cap. Her
  ballots are parsed and HELD out of the tally in the
  same held pool as the other backups'. Release is per
  item, after both rounds, under the Amendment 5 minimum,
  generalized for four backups:
  - Primary cast meets the minimum (≥2 cast with Grok
    among the casters): NO backup ballot enters.
  - Grok among the casters but the primary cast short of
    the minimum: release only as many backup ballots as
    the shortfall needs, in the deterministic order
    chatgpt first, then mistral, then luna, then flare,
    among the backups that cast on the item; the rest
    stay held.
  - Grok not among the casters: every backup ballot cast
    on the item is released into the item's votes — and
    the item still tallies NO-TALLY-GROK-ABSENT (below).
- **Grok's presence is not substitutable.** No released
  backup ballot, and no combination of them, cures Grok's
  absence: with Grok not among the casters the item
  remains NO-TALLY-GROK-ABSENT under Amendment 5, exactly
  as if the backups had not cast.
- **Foundation objections.** A foundation objection
  carried on a backup ballot that ENTERS the tally for an
  item lands as CARRIED-UNDER-OBJECTION with the same
  un-outvotable weight as a primary seat's foundation
  FAILS — per released ballot: an objection on a ballot
  that stays held, including a later backup's ballot held
  while an earlier backup's was released, has no tally
  effect.
- **Rebuttal information:** in queue/session-1 mode each
  backup seat's round-2 set carries its own round-1 ballot
  first, then the primaries' — the backups never receive
  each other's ballots, and the primaries never receive
  any backup's.
- **Named limits (recorded at designation, with the
  owner's knowledge):**
  (a) **Neuron budget.** The lane's free allocation is
  10,000 neurons/day. A full-queue two-round backup issue
  computes to ≈5,000–6,500 neurons — roughly one
  full-queue sitting per day. The seat's role is
  therefore release-on-shortfall only: it is not a
  rotation seat and does not sustain multi-sitting days
  on the free allocation. Neuron spend per issue is
  ledgered by her caller.
  (b) **Model correlation.** The pinned model,
  gpt-oss-120b, is the same model Elon serves via Groq.
  A released Flare ballot adds a ballot, not an
  independent perspective: where independence is the
  point of a release, this seat's weight is a second
  ballot from Elon's model family, and the tally record
  shows it under her own seat id, never as Elon's.
  (c) **Empty first responses.** The lane returned an
  empty result on roughly 1 in 15 calls in the seat test
  (one identical retry landed it). That class is
  tolerated under the standing park-and-resume rule
  (RULE-ALL-002): an unrecovered empty response is a
  non-return for the round, recorded like any seat's.
- **Tally:** Amendment 5 governs the primary tally
  unchanged; `ballots_cast` counts PRIMARY ballots only —
  no backup creates a sitting's quorum by itself.
- **The BACKUP-SEAT-ROUTE board item is NOT discharged
  by this amendment.** That item remains the vote on the
  ChatGPT keepalive/drainer mechanism; Flare's route is
  her standing registered caller, no new mechanism.
- **Prospective only:** sessions 001–012 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 12 — Pilot designated board backup seat #5 (2026-12-16 09:02 CST)

**Authority:** Robb's blanket judgment order, 2026-12-16
09:02 CST, verbatim: "Make your best judgment on anything
that's waiting for me and get it done" — the chair's
judgment applied to the waiting designation question, on
the strength of the seat proof of record: Pilot's scores
are the strongest of any backup seat (fixtures 3/3 exact,
gold 12/12, marked test ballot valid in both rounds,
≈23 s/packet serial, zero API cost;
PILOT-APP-DRIVE-2026-12-16.md). Board composition is
Robb's decision class (RULE-PHX-017); this designation is
made under his delegated judgment order and is recorded
as such — it is distinguishable from Amendments 8–11,
which carry seat-specific direct orders. Record:
PILOT-BACKUP-SEAT-2026-12-16.md.

- **Designation:** Pilot (board id "pilot"; the installed
  Copilot app on ymfm — copilotapp.exe — reached through
  the app-drive surface: pilot_drive.ps1 driving the app
  by deterministic keyboard+clipboard against a pixel map,
  every step verified by PrintWindow reads, fail-closed
  parks on anchor mismatch) is designated BOARD BACKUP
  SEAT #5, after ChatGPT (backup seat #1, Amendment 8),
  Mistral (backup seat #2, Amendment 9), Luna (backup
  seat #3, Amendment 10), and Flare (backup seat #4,
  Amendment 11). Pilot does NOT become a primary seat:
  the primary seats remain Grok, Cami, Elon. A backup
  seat's return to a primary seat requires Robb's direct
  order.
- **The surface (no model pin):** unlike Flare
  (Amendment 11), this seat carries NO model pin — the
  app exposes no model identifier. The tested artifact
  is the surface itself: the app build, the pixel map,
  and the drive, as proven in PILOT-APP-DRIVE-2026-12-16
  (fixtures 3/3 exact; gold 12/12 against the GPT seat
  test keys; marked test ballot on DUAL-EMIT-KEEP-OR-
  CHANGE valid in both rounds, RATIFY / FOUNDATION
  HOLDS; final configuration 17 jobs, 17 DONE, 0 parks).
  A material change to the surface — the app replaced, a
  UI revision that moves the drive's anchors, a different
  app — re-opens seat testing before the changed surface
  may cast a board ballot; the drive parks fail-closed
  on anchor mismatch in the meantime, so a changed
  surface cannot cast silently.
- **Held ballots, quorum release — five backups.** At
  every sitting the runner issues Pilot the same packet
  sets as the primary seats, both rounds, by his
  registered route (the board runner's bench lane →
  bench_call → the pilot_call caller → pilot_drive.ps1
  on ymfm), the sets packed to his 11,000-char cap. His
  ballots are parsed and HELD out of the tally in the
  same held pool as the other backups'. Release is per
  item, after both rounds, under the Amendment 5 minimum,
  generalized for five backups:
  - Primary cast meets the minimum (≥2 cast with Grok
    among the casters): NO backup ballot enters.
  - Grok among the casters but the primary cast short of
    the minimum: release only as many backup ballots as
    the shortfall needs, in the deterministic order
    chatgpt first, then mistral, then luna, then flare,
    then pilot, among the backups that cast on the item;
    the rest stay held.
  - Grok not among the casters: every backup ballot cast
    on the item is released into the item's votes — and
    the item still tallies NO-TALLY-GROK-ABSENT (below).
- **Grok's presence is not substitutable.** No released
  backup ballot, and no combination of them, cures Grok's
  absence: with Grok not among the casters the item
  remains NO-TALLY-GROK-ABSENT under Amendment 5, exactly
  as if the backups had not cast.
- **Foundation objections.** A foundation objection
  carried on a backup ballot that ENTERS the tally for an
  item lands as CARRIED-UNDER-OBJECTION with the same
  un-outvotable weight as a primary seat's foundation
  FAILS — per released ballot: an objection on a ballot
  that stays held, including a later backup's ballot held
  while an earlier backup's was released, has no tally
  effect.
- **Rebuttal information:** in queue/session-1 mode each
  backup seat's round-2 set carries its own round-1 ballot
  first, then the primaries' — the backups never receive
  each other's ballots, and the primaries never receive
  any backup's.
- **Named limits (recorded at designation, with the
  owner's knowledge):**
  (a) **Model correlation.** The app is Microsoft
  Copilot, a GPT-family model — the same broad family as
  the ChatGPT web seat (backup seat #1). A released
  Pilot ballot adds a ballot, not an independent
  perspective: where independence is the point of a
  release, this seat's weight is a second ballot from
  the GPT family, and the tally record shows it under
  his own seat id, never as ChatGPT's. (The Flare/Elon
  precedent, Amendment 11 limit (b).)
  (b) **Single-surface serial drive on Robb's desktop.**
  The drive is one app window on ymfm, strictly serial
  at ≈23 s per packet measured, and it shares the
  desktop with Robb's own use: it parks fail-closed on
  focus loss, clipboard contention, or anchor mismatch
  rather than fighting for the surface, so contention
  shows up as parked legs under the standing
  park-and-resume rule (RULE-ALL-002), never as
  corrupted ballots. Computed from the measured rate
  and labeled as such: a batch-scale set (~543K chars
  of evidence at his 11,000-char cap) is ~50 drive jobs
  — roughly 19 minutes of drive time per round. His
  role is therefore release-on-shortfall only; he is
  not a rotation seat.
  (c) **Admission chain.** Pilot's admission was chained
  to the WRK:00000161 fixture and the WRK:00000162
  SEAT_QUEUES go-live. The fixture scored an H2-class
  disagreement, subclass (ii) over-strict — the route
  proven end-to-end, Tom's UNVERIFIED on a VERIFIED-
  labeled case resting on the packet's truncated
  inlined evidence: a frame/packet-evidence defect, not
  a Pilot defect (Pilot was not a party to the fixture;
  nothing in the 161 record measures this surface). The
  162 go-live is the registration act this amendment
  follows. This seat's proof stands on its own scores,
  recorded above.
- **Tally:** Amendment 5 governs the primary tally
  unchanged; `ballots_cast` counts PRIMARY ballots only —
  no backup creates a sitting's quorum by itself.
- **Relationship to the WRK:00000161 registration:**
  pilot-web's browser-runner registration (bench_call's
  webseat route, GD_WEBSEAT_ENABLED-gated) is unchanged
  by this amendment and remains the checker-partition
  route the WRK:00000162 go-live seated; the board-
  backup route designated here is the app-drive caller.
  If a later act changes pilot-web's checker standing,
  that act's owner reconciles the two routes' branch
  order in bench_call.
- **The BACKUP-SEAT-ROUTE board item is NOT discharged
  by this amendment.** That item remains the vote on the
  ChatGPT keepalive/drainer mechanism; Pilot's route is
  the app-drive build, landed as a mechanism under
  Robb's 2026-12-16 07:24 CST design order and this
  amendment.
- **Prospective only:** sessions 001–012 stand exactly as
  recorded; no earlier tally is recomputed or reopened.
- No other charter clause is altered by this amendment.

## Amendment 13 — Two-seat quorum; the chair breaks a 1-1 tie (2026-12-16 22:03 CST)

**Authority:** Robb's direct order, 2026-12-16 22:03 CST,
verbatim: "We only need two people voting at one time. If
there are three, we use three so that we have a tiebreaker.
If there are only two, you break the tie. And then we log
the times that happened to see if anything broke on the
other side, and if it doesn't, we'll stick with that
process." ("You break the tie" is addressed to Phoenix, the
chair.) Board process is Robb's decision class
(RULE-PHX-017); no board vote is required or taken.

- **Quorum is two voting seats.** A board vote needs only
  two seats voting at one time. When three seats are
  available to vote, three vote: the odd count is the
  built-in tiebreaker and the 2-of-3 majority decides —
  no chair involvement, no tie possible.
- **Two seats, split 1-1: the chair breaks the tie.** With
  exactly two voting seats, 2-0 and 0-2 decide as before.
  A 1-1 split (two cast ballots, differing verdicts) no
  longer tallies to REWORK by arithmetic: the item stands
  **TIE-AWAITING-CHAIR**, unsettled, its cast ballots
  standing, until the chair records a deciding call. The
  chair's call resolves THOSE ballots — the item is never
  re-voted on account of the tie.
- **Scope over the chair-never-votes bar:** §7 and
  RULE-PHX-011 bar Phoenix from voting; this amendment
  carves out the tie-break ONLY. The chair casts no
  ordinary ballot, authors no ballot in either round, and
  still never verdicts its own builds on the bench. A
  chair tie-break is a distinct, recorded act class: the
  chair records the call in the cycle state's
  `chair_tiebreaks` for the tie's session, and the runner
  applies it at the next session's open.
- **Grok's foundation veto is UNCHANGED.** A Grok
  FOUNDATION FAILS remains un-outvotable at any count —
  including by a chair tie-break: an item under a
  foundation objection tallies CARRIED-UNDER-OBJECTION
  before any tie-break is considered. Grok's presence
  rule is likewise unchanged: no Grok ballot, no tally
  (NO-TALLY-GROK-ABSENT), and no chair call cures it.
- **Incomplete ballots are untouched.** RULE-ALL-002
  stands: a ballot already cast, or an incomplete ballot
  in flight, parks and resumes as that ballot and is never
  substituted. The quorum counts COMPLETED cast ballots;
  a seat that started a ballot is never replaced mid-ballot
  to manufacture a quorum or a tiebreak.
- **The tie-break log (the experiment's evidence).** Every
  chair tie-break is logged as its own record — item, the
  two seats' ballots, the chair's deciding call, session,
  timestamp — in **BOARD-TIEBREAK-LOG.jsonl** (append-only,
  in the cycle state's home), with the running count
  carried in the cycle state. When any later break or fix
  record names a tie-broken item as its cause, the log
  gains a broke-marker on that tie-break and the revert
  condition below is FLAGGED in the log, loudly. The flag
  is the signal; the revert itself is enacted by a
  further charter act, never silently by the runner.
- **Revert condition (Robb's, verbatim in substance):** if
  something breaks because of this system, we learn from
  it and go back to three — the tally reverts to the prior
  rule (Amendment 5 as it stood: majority of cast, at
  least 2 cast, Grok among the casters, a tie is REWORK)
  and the break is filed as the lesson. If nothing breaks,
  the process stays.
- **Scope over Amendment 5:** Amendment 5's tie clause is
  superseded FOR THE TWO-CAST-BALLOT CASE ONLY. Every
  other Amendment 5 provision — tally on cast ballots,
  majority rule at three or more cast, the 2-cast minimum,
  Grok mandatory, the foundation rule — stands unchanged.
  Splits at even cast counts above two (reachable only
  through backup releases) keep Amendment 5's REWORK.
- **Prospective only / session 013 cutover:** this
  amendment governs tallies of sessions CONVENED after its
  enactment. Session 013 was convened before enactment and
  is in flight under the pre-amendment runner process; it
  closes under Amendment 5. The amended runner takes
  effect at the chain's next process start — code is never
  hot-swapped into a live chain. Sessions 001–012 stand
  exactly as recorded; no earlier tally is recomputed or
  reopened.
- No other charter clause is altered by this amendment.
  In particular §6's work-window rule is untouched: a
  production window still opens only on a recorded
  tests-viable vote under the tally rule in force for that
  session (RULE-PHX-018 stands).

## Owner Ruling — Manual acts: board approval with a conditional stay (2026-12-15 10:42 CST)

**Authority:** Robb's ruling, 2026-12-15 10:42 CST, verbatim:
"Anything you do manually has to go to the board for approval,
and you get a conditional stay to do that work until the
automation is done." (This refines Robb's 10:41 CST framing;
the refined form governs.)

- **Standing rule:** any manual act by Phoenix must go to the
  board for approval. The act receives a CONDITIONAL STAY: it
  may continue manually while approval is pending and until
  its automation is complete.
- The stay does NOT replace board approval, and it is not a
  blanket exemption. Approval is still owed on every manual
  act; the stay only governs the interim.
- **Application to M1–M5** (MANUAL-ACTS-FOR-BOARD-2026-12-15.md,
  WRK:000002AE): the five acts are NOT closed by this ruling.
  They continue by hand under the stay, and they are re-queued
  for a board approval ballot under Amendment 5 (see the
  requeue block in BOARD-CYCLE-STATE.json). Session 004's
  recorded tallies stand; this ruling is an owner ruling, not
  a board tally.
- Mechanizing all five acts is directed work, filed at the
  head of the repair list in priority order: AUTO-M2
  (WRK:000002B1, return roll-up as a runner step), AUTO-M1
  (WRK:000002B2, ChatGPT phone-home leg execution), AUTO-M5
  (WRK:000002B3, change-control door for scheduled-job body
  edits), AUTO-M3 (WRK:000002B4, chair-intervention rule plus
  runner self-watch), AUTO-M4 (WRK:000002B5, pre-dispatch gate
  for fix-wave compositions).
- No other charter clause is altered by this ruling.

## Rename — the dispatcher is now the Hub (2026-12-15 10:54 CST)

**Authority:** Robb's direct order, 2026-12-15 10:54 CST: rename
the dispatcher to "the hub" because "dispatcher" sounds like it
makes a decision and it shouldn't.

- The component formerly named "the dispatcher" (the
  graph-dispatcher estate: routing, the convening runner, the
  drains) is now named **the Hub**. The Hub routes by rule and
  judges nothing; judgment sits with the board and the bench,
  never with the Hub.
- "dispatcher" is retired as this component's name. Where this
  charter or another standing document says "dispatcher" for
  this component, read "the Hub".
- Names only in this pass: no filesystem path, directory,
  module, or code identifier changes. The Hub's legacy
  addresses — ~/workspace/toolshop/graph-dispatcher/ and
  everything under it — stay in force so running machinery and
  crons do not break. Migrating the paths to a Hub address is
  a separate future scoped item, noted in the rename row.
- Historical records — session records, ballots, dated logs,
  day-memory entries — are NOT rewritten; they keep the name
  in force when they were written.
- Filed as WRK:000002B6 (Phoenix main, 2026-12-15).

## Chair Decision — Ballot dispatch returns to the runner after session 010 (2026-12-16 04:02 CST)

**Authority:** Robb's direct order, 2026-12-16 ~03:25 CST:
"I need you to send the ballots until that mechanism is
fixed." Sessions were hand-sent by the chair under that
order (session 009, recorded in its session record;
session 010 prepared as a hand-send). Robb, 2026-12-16
~04:02 CST, on whether hand-sending continues: "It's not
my call it's now yours. Get it done." The decision below
is the chair's, made under that delegation.

- **Decision:** session 010 is the LAST hand-sent board
  session. From session 011 onward, the runner dispatches
  ballots, standing behind the content-verification gate
  built under WRK:000002CE: a runner-assembled packet set
  must inline its cited exhibits and pass content
  verification before any dispatch.
- **Fallback:** hand-sending remains the fallback only.
  If a runner-assembled packet fails the content gate,
  dispatch halts, the chair hand-sends that session, and
  the failure is reported to Robb and recorded.
- **Basis:** WRK:000002CE was built and verified
  2026-12-16 — the packet assembly now inlines cited
  exhibits and content-verifies before dispatch (full
  runner battery after the runner repairs: 85 cases ALL
  PASS; Grok adversarial VERDICT: HOLDS; Cami two-call
  PASS / VERIFIED; SWARM-WRK000002CE-2026-12-16.md). The
  condition in Robb's 03:25 CST order — "until that
  mechanism is fixed" — is therefore met, and the chair
  ends the hand-send on that basis.
- Session 010 itself is unchanged: it remains hand-sent
  as prepared, and its queue and packets are not altered
  by this decision. No other charter clause is altered.

## Amendment 14 — Tom and Pilot seated as primary board voters (2026-12-19 16:19 CST)

Robb's direct orders, by voice in the flip-continuation chat, 2026-12-19: "Okay, get it done" (16:19 CST — make Tom a board voter) and "Do the same thing with Pilot" (16:19 CST). Steer, 16:20 CST: the voter call order for the two new web voters is Tom FIRST, Pilot SECOND (reserve), because Pilot has the higher burnout rate. Work item WRK:00000551.

- **Decision:** Tom (board id "tom", web seat tom-web, the Gemini app on ymfm) and Pilot (board id "pilot", web seat pilot-web, the installed Copilot app on ymfm) are PRIMARY board seats. The primary roster is grok, cami, elon, tom, pilot — in that order, so a web voter is called on Tom's route first and Pilot is the second-called web voter (reserve).
- **Pilot's Amendment 12 backup designation is superseded** by this promotion: Pilot leaves the backup pool (a seat cannot hold a primary cast and a held backup ballot on the same item). The backup roster is chatgpt, mistral, luna, flare.
- **Tally rules unchanged:** Amendments 5 and 13 govern (majority of cast, at least 2 cast, Grok among the casters; Grok FOUNDATION FAILS un-outvotable; NO-TALLY-GROK-ABSENT intact). Both new seats' ballots count as primary casts.
- **Routes:** the board runner's bench lane — tom via bench_call → tom-web → tom_call → the Gemini app-drive on ymfm (the WRK:00000161 webseat browser-runner route stays superseded for board work); pilot via bench_call → pilot_call → the Copilot app-drive on ymfm. Sets packed to 11,000-char caps for both. On the Oracle board host, both callers ride the ballot bridge (ballot_bridge_install_shims + bridge allowlist, WRK:00000551).
- **Registry standing:** seat-registry.json carries work type "board", partition "board_partition" [grok, cami, elon, tom-web, pilot-web], role "board-primary" for both seats.
- **Named limit (recorded, decided by Robb with it in view):** Tom and Cami are the same model family (Gemini); a Tom ballot beside a Cami ballot is a second ballot, not an independent perspective (the Flare/Elon and Pilot/ChatGPT correlation precedents). Robb ordered the seating after this was put to him.
- Prospective only: sessions convened before this amendment's host-state landing close under the roster they convened with.