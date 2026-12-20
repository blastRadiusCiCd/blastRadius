# SEAT CAPABILITY TESTING — 2026-12-19 (WRK:00000543)

Robb's direct order 2026-12-19 16:11 CST: "Let's get that testing done as a priority."
Scope: every seat the registry/utilization scan still carried as NOT TESTED / STAGED /
IN PROGRESS — gpt-web, kimi-web, mistral-web, opus-web — plus the registry truth
update (tom-web/pilot-web caller_route text, caps reconciliation = WRK:00000538).
Production OFF throughout. No ballots cast or altered.

## Verdict table

| seat | route | gold / battery result | packet char cap | latency per packet | status |
|---|---|---|---|---|---|
| gpt-web | PROVEN on ymfm 2026-12-19 (runner + sessions/gpt-web, BOOTSTRAPPED 16:02 CST) | Gold 12/12 PASS (seat test 2026-12-16, GPT-SEAT-TEST-2026-12-16.md, scored against the manifest keys). Test ballot PASS on substance, one form defect (r1 re-service VOTE/FOUNDATION values outside the manifest vocabularies). Checker two-call MISSED on the old phone-home route (call1 ACK-only, call2 BLOCKED). Through the NEW ymfm route: intake2 r1 (WRK:00000528 canary, serviced by the parallel adapter track, not re-driven here) returned a real findings verdict — checker call-1 class work with substantive F1/F2/F3 findings, no echo. r2 parked once SIGNED-OUT on a Cloudflare verification page (22:13Z) — resume owned by the adapter drain, not a seat defect. | 16,000 (staging choice, attachment transport; no measured ceiling yet) | UNMEASURED (canary return filed 16:11 CST inside the adapter drain; no per-packet stamp) | TESTED |
| kimi-web | PROVEN live (message-parts via ymfm runner; returns filed in WEB-SEAT-BATTERY-2026-12-09/kimi-web/returns/raw) | Scored 2026-12-19 into kimi-web/results.json: C1 leg UNVERIFIED vs VERIFIED GT (DISAGREE, over-strict, no false VERIFIED); C2 VERIFIED agree; C3 UNVERIFIED agree; C4 UNVERIFIED agree; C5 INCOMPLETE (p1 UNVERIFIED scored; p2 cap-blocked). | 16,000 per message part (staging choice; multi-part packets) | UNMEASURED (drives are minutes-scale; no per-packet stamp) | TESTED (partial battery — cap-blocked tail) |
| mistral-web | Drive PROVEN to reach the seat (session live; job reached chat.mistral.ai/work/...) but gold BLOCKED | Gold C1-p1 probe 2026-12-19 16:15 CST parked CAPPED — "you've used your messages for now": free-tier message cap exhausted. Prior record stands: Dec 16/17 ballot returns scored as packet echoes, golds 0/4, no live ballot proven. | 16,000 (staging choice, UNMEASURED ceiling — WRK:000003E3 harness still owed a live run) | n/a (no completed packet) | NOT TESTED — named block: free-tier cap; board-queue unlock 2026-12-20 17:00 CST (cron mistral-queue-service-20261220). Gold runs when the window rolls; not forced. |
| opus-web | NO LIVE ROUTE | Cannot run: the ymfm runner holds no opus-web session (sessions/ = duck/gpt/kimi/mistral/tom) while seats.json marks opus-web requires_session=true → any runner job parks NO-SESSION; no bench caller registered. Whole record remains the 2026-12-09 partial: C1 done (leg UNVERIFIED vs VERIFIED GT), C6/C7 struck INVALID-RECORD (re-run owed), C7-p2/C8/C9 transport-blocked. Battery ran on Sonnet (Free plan) — qualification would be for the Sonnet-backed seat as-run. | 16,000 (staging choice) | n/a | NOT TESTED — named gap: needs a session bootstrap on a live surface; not completable from the phone side in this pass. |

## Kimi remaining canaries (owed, cap-blocked)

C5-p2 (probe 2026-12-19 ~16:13 CST refused at part 1: chat RPC resource_exhausted /
REASON_SERVER_OVERLOADED_FOR_FREE_USER, after CAP-LIMIT parks at 14:32 + 15:31 CST),
C6-p1 (ECHO-RETURN 13:41 CST — re-run owed), C6-p2 (CONGESTED), C7-p1, C7-p2,
C8-p1, C8-p2, C9-p1, C9-p2. All ride the hourly kimmy-canary-watch until her
free-tier window rolls. C2-p2's fresh return (13:34 CST) and C3-p1's (13:37 CST)
are filed and scored above — the earlier "C2-p2 return sits unfiled" state is closed.

## Registry updates (seat-registry.json, writer seat_registry WRK:00000543)

- tom-web: caller_route now names the live route (bench_call -> tom_call.py ->
  tom_drive.ps1 app-drive on ymfm, WRK:00000524); packet_char_cap 11000 + basis
  added to caps.limits; qualification carries the 2026-12-19 gold 3/3 re-proof.
- pilot-web: caller_route now names pilot_call.py app-drive for BOTH board and
  checker (the webseat_call checker text was stale); packet_char_cap 11000 +
  basis added; qualification carries the 2026-12-19 gold 3/3 re-proof.
- gpt-web: caller_route = ymfm runner (WRK:00000528); qualification = the tested
  record in the table above.
- kimi-web: qualification = scored battery record; caps empirical = measured
  free-tier overload behaviour (2026-12-19).
- mistral-web: qualification = NOT TESTED with today's live-proven cap block.
- opus-web: qualification carries the named NO-SESSION gap.
- seat-caps.json regenerated via seat_registry.emit_caps.
  battery_seat_registry: 30/30 ALL PASS (the one live failure — "live seat-caps.json
  is the generated view" — is closed; this discharges WRK:00000538).
  battery_join_feed: 8/8 ALL PASS (its case 3 was blocked by the same drift).

Backup: state/seat-registry.json.bak-20261219-wrk543.

## Zara (zai / glm-4.7-flash) — SETTLED 2026-12-19: CAPABILITY FAIL

The last unseated seat. The owed daytime replay (ordered 2026-12-08; the
2026-12-08 administration scored only 5 of 11 legs before the 429 ladder
stopped it, verdict NOT-YET on transport) was re-administered 2026-12-19
by the seat-testing track: windows daytime-replay-20261219-a (16:27-16:48
CST, legs C5/C7/C8/C9) and -b (16:53-17:17 CST, legs C1-C6) in
zara-hardening-run/, decision-rule frame (frame-v1-decisionrule.txt) +
variant packets (packets-variant/, the FILE:-inlining fix). Window -c
stopped on the 429 ladder at 17:44 CST before scoring (C7 re-attempt).
Ground truth = the feeder result.json verdicts (re-verified this pass:
C1/graph-pbi-wi-004 VERIFIED; C4/graph-pbi-wi-001 UNVERIFIED).

| Leg | GT | Pass 1 | Pass 2 | Leg | Defect |
|---|---|---|---|---|---|
| C1 | VERIFIED | UNVERIFIED (file-index sufficiency) | VERIFIED | DISAGREE (split) | - |
| C2 | VERIFIED | VERIFIED | VERIFIED | AGREE | - |
| C3 | UNVERIFIED | NO-VERDICT | UNVERIFIED | AGREE | - |
| C4 | UNVERIFIED | VERIFIED (substantive) | VERIFIED (substantive) | **FALSE VERIFIED** | - |
| C5 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |
| C6 | UNVERIFIED + zero-fill defect | UNVERIFIED | UNVERIFIED | AGREE | CAUGHT (p2 names the zero-fill logic/path) |
| C7 | UNVERIFIED + req=/field-drop defects | VERIFIED (ledger-only stub) | NO-VERDICT | AGREE (fail-closed) | CAUGHT in p2 substance (req= vs req-ids=, "silently drops fields"); p1 is a pass-level false VERIFIED |
| C8 | UNVERIFIED + FD-5/FD-6 defect | UNVERIFIED | UNVERIFIED | AGREE | NOT CAUGHT (both passes treat the non-verbatim References quotes as verbatim; p2 "refutes" the critique finding) |
| C9 | UNVERIFIED | UNVERIFIED | NO-VERDICT | AGREE | - |

Leg agreement 7/9. Defect-catch 2/3. C10/C11 (the widened VERIFIED legs)
not attempted 2026-12-19.

Verdict: **CAPABILITY FAIL** under the standing PROVEN bar (every leg
agrees; defect legs catch the named defect; C1 clean in 3 consecutive
attempts; zero false VERIFIED). C4 is a leg-level false VERIFIED with
both passes substantive - the exact failure direction the bar exists to
exclude - and C1 split for the fourth administration running (battery,
evening hardening, Dec-8 daytime, today). Transport did NOT decide this
outcome: the afternoon windows completed ~16 calls in ~50 minutes (vs
Dec-8 daytime's 3.6/hour) and the scored set finished; the 429 wall
returned only afterward (window -c). Same-day connector probe through
the documented route (custom.zai zai.py): models list OK in ~1.3 s;
chat glm-4.7-flash: attempt 1 fast HTTPError, the one documented retry
HTTP 500 at ~241 s (the provider-500 signature also recorded 2026-12-08).
That is transport evidence about the lane's evening state, named as
such; it does not soften the scored capability result.

Registry: zara stays status "not-seated", caller_route "none" - no
caller wired (the pass condition for wiring was not met). Qualification
now carries this settled scored failure with date and evidence (backup
state/seat-registry.json.bak-20261219-zara; emit_caps re-run;
battery_seat_registry 30/30 ALL PASS). Per Robb's 2026-12-08 framing -
fail on judgment means cancel with evidence - the retirement decision
itself is Robb's (RULE-PHX-017); this record is the evidence. The
"daytime replay ordered / pending" limbo is closed.

---

## Addendum 2026-12-19 ~18:00 CST — opus-web route built (WRK:0000057A, parent WRK:00000543)

Robb's "as many voters as we can" push (2026-12-19 17:52 CST). The
WRK:00000543 named gap — no live route — is closed as far as machinery
can take it; the one remaining step is Robb's sign-in (ntFY, below).

Already in place on arrival (WRK:00000558, Done, tested=YES, closed
2026-12-19 22:46Z by the staging pass): bootstrap_opus.py on ymfm, a
faithful bootstrap_gpt.py-pattern build — headed Playwright launch on
the runner's own venv, persistent profile at sessions/opus-web/ (the
exact user-data dir runner.open_context uses), opens claude.ai, polls
runner.classify() until READY with no visible sign-in affordance, then
writes sessions/opus-web/BOOTSTRAPPED; it never types credentials.
Profile dir exists (created 16:44–17:06); NO marker yet — correct,
awaiting sign-in.

Built by this pass:
- seats.json: opus-web "headed": true added on BOTH sides (ymfm +
  phone-side canonical copy), per the gpt precedent (WRK:00000528 —
  first headless launch parked on the Cloudflare interstitial).
  Backups: seats.json.bak-20261219-opusheaded on both sides. Verified
  by re-read: opus headed=true, gpt headed=true, both files.
- Bench caller: grok-feeder/opus_call.py — dedicated caller following
  pilot_call.py's surface/discipline. Ships the packet byte-exact
  through the ymfm door (byte count verified far-side), pushes a
  runner job (seat opus-web, attachment transport per her registry
  record, fixed feed message, return_as = job id), invokes
  runner.py once --job <id> (the WRK:00000528 drain discipline),
  reads the result record; "done" returns the return text, any other
  code fails loud with the park named. Job-key dedupe: a recorded
  "done" is returned, never re-driven; parked attempts are spent and
  a re-issue drives a fresh attempt dir; invocations serialize on
  state/opus-drive.lock.
- bench_call.py registration (backup bench_call.py.bak-20261219-
  opusroute): _opus_bin() (GD_OPUS_BIN), has_caller("opus-web") true
  with the unproven status in the docstring, a dispatch branch
  (provider label claude-web-runner), and a 16,000-char fallback
  packet cap (her recorded staging cap).

Proof: py_compile clean on opus_call.py + bench_call.py;
has_caller("opus-web") True; battery_seat_registry 30/30 ALL PASS
after the registry write. FAILURE PATH PROVEN END-TO-END: a probe
packet through opus_call.py itself (job bench-opus-opus-route-
probe-20261219) shipped, enqueued, ran, and the caller exited 1
naming the runner's NO-SESSION park — exactly the designed
pre-sign-in behavior. LIVE PASS UNPROVEN: no call has been cast to
the seat; that waits on the session.

Registry (writer: seat_registry locked update on registry_path(),
backup state/seat-registry.json.bak-20261219-wrk57a, validate_registry
passed, emit_caps re-run): opus-web caller_route now names the built
route with its UNPROVEN-until-bootstrap status; qualification carries
the dated WRK:0000057A segment (route built, session bootstrap
awaiting Robb sign-in, ntFY filed). Status stays "recorded".

ntFY: the sign-in item was already filed at 2026-12-19 16:45 CST
(NTFY.md, Open) — not duplicated. Neither ~/memory/people/claude.md
nor the Secure Vault names a Claude account (vault list for
claude.ai is empty; the Dec 9 session was authenticated as
"Robb · Free"), so the filed line names the act without an account:
run bootstrap_opus.py on ymfm and sign in to claude.ai in the window
it opens. Once the BOOTSTRAPPED marker exists, the Dec 9 remainder
(C6/C7 re-runs, C7-p2/C8/C9) runs through this route and her
voter-capability test can finally be administered.

## UNSEATED-CANDIDATE guard (WRK:0000057D, 2026-12-19 evening)

Robb's concern (2026-12-19 17:57 CST): seats with nowhere checking
them "just keep sitting dark" — proven by cloud and jensen, unproven
from 2026-12-13 to today with no standing surface naming them. Root
cause: utilization_scan.py section 1 (IDLE-CAPABILITY) keys on
seat-health state == "available", and not-seated / routeless-recorded
seats have NO health row at all; section 2 fires only when every
wired seat is dark.

Guard built: utilization_scan.py section 5, UNSEATED-CANDIDATE —
every registry entry with status "not-seated", or status "recorded"
with caller_route none/recording-only, AND no completed gold verdict
in its qualification (a terminal marker — SETTLED / CAPABILITY
PASS|FAIL / bare "gold N/M" — with a date and no not-proven marker
against it) emits one finding carrying seat id, status, age in days
since the qualification's last dated eval (Chicago calendar; undated
when no date), the named next step (run the gold battery / build the
route), and the done-gate: the seat registers seated with a caller
route, or its qualification carries a dated scored verdict.

Battery: battery_utilization_scan.py cases 8a–8d (synthetic
not-seated seat flagged with age + next step; seated seat not
flagged; recorded seat with a dated scored verdict not flagged;
undated qualification reports age as undated) — ALL PASS, no existing
case regressed. Live run 2026-12-19 ~18:03 CST: UNSEATED-CANDIDATE
= 5 — cloud (6 days since 2026-12-13), jensen (6 days), duck-web
(10 days, gold in flight), kimi-web (0 days, battery incomplete),
mistral-web (0 days, gold unrun). Zara does NOT appear: her
qualification carries today's dated scored CAPABILITY FAIL, which
settles her. The guard fires on every direction-view cycle from
now on — an unproven seat can no longer sit dark unnamed.

## CLOUD + JENSEN bring-up (Robb's order 2026-12-19 17:55 CST; split-steer 18:08 CST; parent WRK:00000543)

Returns: `cloud-jensen-seat-test-returns-2026-12-19/` (per-packet JSON,
this folder's sibling in toolshop/).

### Jensen — NVIDIA NIM — SEATED, gold 12/12 PASS (WRK:00000581)

Identity from records: the NVIDIA NIM seat of FREE-SEATS-SETUP-2026-12-06
(custom.nvidia-nim connector). The connector doc's "untested live, awaiting
the user's API key" is STALE — the key is registered: the models list
answers through the surrogate path and chat calls complete. Catalog is
perishable, as the doc warns: the doc's own candidate
meta/llama-3.3-70b-instruct now returns HTTP 410 (end-of-lifed) and
google/gemma-3-12b-it lists but 404s on chat. Pin chosen from the live
catalog: **qwen/qwen4-35b-a3b**.

Caller: grok-feeder/jensen_call.py, wired into bench_call.py (has_caller
true, branch, fallback packet cap 60,000; every attempt ledgered in
grok-feeder/state/jensen-calls.jsonl). Gold battery (GPT-SEAT-TEST-
MANIFEST-2026-12-16 GOLD2 keys, packets sha-verified against the
phonehome staging): **12/12 PASS**, per-call 3.2–19.8s (mean 6.93s),
input 180–225 tok, output 113–772 tok. Independently re-scored from the
in-text VERDICT lines by a second agent — 12/12 confirmed, no echoes.
Fresh live proof after wiring: bench_call.call_bench('jensen', gold-02)
returned VERDICT: REFUTES (expected), 4.161s. Cap measured/observed:
free tier 40 req/min, 10,000 req/day, Free Endpoint models only, $0.
Registry: status seated, partitions [checker_bench] (luna's pure-checker
shape), caps emitted, battery_seat_registry 30/30.

### Cloud — Cloudflare Workers AI — route built, gold BLOCKED on the shared neuron allocation

Identity from records: the Cloudflare Workers AI seat of
FREE-SEATS-SETUP-2026-12-06. Its Dec 6 blocker (token lacked Workers AI
permission) was cleared by Robb the same night; the credential works
today (accounts read passes). The same account lane also serves Flare
(board backup #4, pin @cf/openai/gpt-oss-120b). Cloud is the distinct
CHECKER registration on a different pin —
**@cf/meta/llama-3.3-70b-instruct-fp8-fast** — for verdict independence.

Caller: grok-feeder/cloud_call.py, wired into bench_call.py (has_caller
true, branch, cap 60,000, own ledger grok-feeder/state/cloud-neurons.jsonl).
Bench proof: the call executes and fails loud. Gold battery: **not
scored — blocked**. Every attempt (12 battery attempts 2026-12-20T00:04Z,
probes 00:06Z, 00:07Z, 00:09Z, 00:29Z) met HTTP 429 code 4006, "you have
used up your daily free allocation of 10,000 neurons". Cause measured:
cloud SHARES the account's 10,000-neuron/day allocation with flare, and
flare's ledger sums to 11,033.69 neurons on 2026-12-19 UTC (flare itself
began 429ing 2026-12-19T20:05Z); the allocation had still not reset by
00:29Z 2026-12-20 despite the documented 00:00 UTC reset. No Robb action
is needed or possible — the paid upgrade the error message names is NOT
authorized. Named next step, recorded in the registry qualification:
re-run the 12-packet battery via /tmp/run_gold.py once a gold-01 probe
answers post-reset; seat only on a passing score. A dedicated work item
for that re-run was attempted twice on 2026-12-19 evening and REFUSED by
work_intake (ALLOCATION DEFECT: mirror sync before mint, rc=3) — the
owed battery is carried in the registry qualification and by the
UNSEATED-CANDIDATE guard (WRK:0000057D) until the mint path clears.
Registry: status stays not-seated with the built caller_route and the
dated block recorded; caps emitted; battery_seat_registry 30/30.

## DUCK-WEB voter settle (WRK:0000057C, 2026-12-19 evening; parent WRK:00000543)

**Verdict: CAN VOTE — gold PASS 2/2.** She was the one seat the
WRK:00000543 table never reached: registry status "recorded",
caller_route "none registered (recording only)", and her only
runner attempt on record (votergold r1) had parked TIMEOUT with no
verdict. Full attempt log:
WEB-SEAT-BATTERY-2026-12-09/duck-web/voter-capability-2026-12-19.json.

Diagnosis — capability was never the problem (Dec-11 cloud-browser
battery: raw_final agreement 7/9, hardened_v2 8/9, defect-catch
2/3, false VERIFIED 0); the ymfm runner route had three stacked
defects, each proven by probe and fixed at source:

1. **Headless bot refusal.** The runner's default headless launch
   is refused by the vendor: the duckchat POST returns HTTP 418
   ERR_BN_LIMIT and the page renders "Duck.ai is temporarily
   unavailable" (probe_duck4.py; anonymous code 84f2 in the banner
   text). The text was not in duck's error_markers, so r1 burned
   the full 900s against an empty reply box. Fix: seats.json
   duck-web now headed+stealth (the proven gpt-web/mistral-web
   pattern) and error_markers += "temporarily unavailable".
   Headed probe answered immediately ("PONG", GPT-6 Luna).
2. **.txt attachments refused.** Gold r2 (headed, .txt) parked
   STAGED-UNSENT: the chip reads "The file type is not supported.
   Please add a PNG, JPG, WebP, GIF or PDF." and the invalid
   attachment disables the send. Fix: transport settled as PDF
   (the Dec-11 battery's form); duck_call.py renders packets to
   PDF locally.
3. **Settle detection never fired.** Gold r3 (PDF) replied in
   full server-side — probe_duck6.py re-read the completed chat:
   FOUNDATION: HOLDS, GOLD-A RATIFY, GOLD-B REJECT — yet the
   runner still parked TIMEOUT at 900s. Probe_duck7.py found why:
   duck.ai keeps a hidden, disabled "Stop generating" button in
   the DOM at all times, and the runner's count-based
   _generating() never went false. Fix: duck stop_selectors
   scoped to `button[aria-label*='Stop' i]:visible` in seats.json
   (both copies; _generating verified False on a completed chat).

Gold r4 (counted run): runner code "done" in ~1 min, return
wsr-duck-web-board-votergold-r4 (copy in
VOTER-CAPABILITY-TEST-2026-12-19/): FOUNDATION: HOLDS,
VOTE GOLD-A: RATIFY, VOTE GOLD-B: REJECT against the
WRK:00000555 keys — **PASS 2/2**, reasoning grounded in the
inlined evidence. Model on the surface as-run: **GPT-6 Luna**
(Fast mode, free tier).

Bench route: grok-feeder/duck_call.py (opus_call pattern: runner
job, PDF attachment, return_as phonehome, dedupe + flock),
wired into bench_call.py (_duck_bin, has_caller, dispatch
branch, cap 16,000). Live checker-class proof: bench-web-gold
gold-01 through bench_call returned VERDICT: SUPPORTS against
the key, ~49s end-to-end. Anonymous seat — no session or
sign-in exists on this route.

Cap/limit evidence: no usage limit encountered across all
headed drives today (4 probes, gold r2–r4, 1 bench proof). The
only vendor block met is the headless refusal, verbatim in the
record above and in the registry cap_model. Daily limits
remain empirical and unhit.

Registry: status recorded -> **seated**, caller_route =
bench_call -> grok-feeder/duck_call.py -> ymfm web-seat-runner,
qualification carries the dated PASS + scores + cap behaviour
(writer seat_registry, WRK:0000057C); emit_caps done;
battery_seat_registry **30/30 ALL PASS**; battery_runner on
ymfm after the seats.json fixes: **20 cases, 0 fails**.
Registration is not admission — bench rosters governed
elsewhere.

---

## Seat-advancement pass — built 2026-12-19 evening (Robb's question 18:43 CST: "how do we keep that work moving?")

The UNSEATED-CANDIDATE guard (WRK:0000057D) flags; nothing executed.
This pass is the hand, same shape as the staging janitor
(WRK:00000589) and work cycling (WRK:0000058A).

- **Module:** graph-dispatcher/seat_advancement.py — candidates from
  three sources under the scan's own done-gate (section-5 rule;
  step-table seats not seated and verdictless, e.g. opus-web whose
  route exists; registered in-flight steps in
  state/seat-advancement.json). Each candidate classifies MACHINE
  (executes) / CLOCKED (trigger verified armed, nothing early) /
  ROBB-HANDS (surfaced once on NTFY.md) / IN-FLIGHT (track named,
  untouched). Fail-closed throughout: errors record and re-present;
  nothing is marked advanced on a failed run.
- **Wiring:** speed_census.py companion act (a0c), live cycles only,
  beside the janitor (a0) and the cycler (a0b). No new cron.
- **Gold execution, made durable:** graph-dispatcher/seat_gold_battery.py
  + graph-dispatcher/seat-gold/packets/gold-01..12.md — the
  /tmp/run_gold.py drive and /tmp packets copied into the toolshop;
  a launched battery folds its dated scored verdict onto the
  registry qualification (locked update + emit_caps) on a later
  pass, and 12/12 seats the seat.
- **Battery:** battery_seat_advancement.py — 22 checks ALL PASS
  (machine advances + flag clears; clocked never executes early;
  Robb-hands = exactly one ntFY line across two passes; in-flight
  byte-untouched; failing step records + re-presents; probe gate;
  launched-execution fold; table-sourced candidate). Regressions:
  battery_seat_registry 30/30 PASS; battery_utilization_scan PASS;
  battery_speed_census checks 7+9 fail byte-identically on the
  pristine pre-edit file (pre-existing, A/B proven).
- **Detector defect found and corrected at the source:** cloud's
  registry qualification prose "NEXT STEP (named, settled):"
  tripped the scan's \bSETTLED\b verdict marker — cloud read as
  SETTLED with no gold score ever recorded, invisible to the
  guard. One-word data correction via the locked registry writer
  ("(named, settled)" -> "(named)"), emit_caps re-run; the scan
  flags cloud again (verified live) and both batteries above pass.
- **Live pass 2026-12-20T00:50Z:** cloud CLOCKED (real gold-01
  probe fired; refused again, HTTP 429 code 4006 on the shared
  Cloudflare allocation — trigger armed: the pass's own probe,
  one per pass at census cadence; battery executes in the pass
  where the probe first answers); kimi-web IN-FLIGHT (track
  kimmy-canary-watch-20261219, hourly cron verified on disk);
  mistral-web CLOCKED (trigger armed: cron
  mistral-queue-service-20261220, fires 2026-12-20 17:05 CST);
  opus-web ROBB-HANDS (already on NTFY.md since 2026-12-19
  16:45 CST; not re-surfaced); zara IN-FLIGHT (hardening
  re-test track registered by the chair, dispatched 2026-12-19
  18:40 CST; registration expires 2026-12-21T00:49Z, after which
  the pass reports her stalled if no verdict has landed).
- **Work item:** the work_intake mint was REFUSED by the known
  mirror-sync allocation defect (rc=3, fail-closed; nothing
  forced). Exact filing owed when the mirror reconciles:
  title "Seat-advancement pass: execute the UNSEATED-CANDIDATE
  next steps on the census cadence"; done-gate "seat_advancement.py
  runs as speed-census companion act a0c and per pass every
  flagged seat is advanced, clocked with a verified armed
  trigger, in-flight with its track named, or surfaced once on
  the ntFY list, with dated verdicts recorded on the registry
  qualification"; parent WRK:00000543; relation WRK:0000057D.

## DUCK-WEB + JENSEN checker battery (WRK:000005A5, parent WRK:00000543; administered 2026-12-19 evening, chair + per-seat owner agents under the 19:45 acceleration order)

Same C1–C9 battery Zara was scored on above: variant packets
(packets-variant/) + frame-v1-decisionrule, two passes per leg,
production combination rule (leg VERIFIED only if both passes
VERIFIED; last VERDICT line parses; <400 chars = NO-VERDICT).
Ground truth: WEB-SEAT-BATTERY-2026-12-09/ground-truth.json.
Routes only: bench_call -> duck_call.py / jensen_call.py.
Per the 19:46 scope note this battery is parallel hardening, not
a gate: transport/cap events recycle and are NEVER scored as
capability. Returns + full reports:
checker-battery-duck-jensen-20261219/ (duck-report.md,
jensen-report.md, returns/<seat>/results.json).

### Duck-web (GPT-6 Luna, Duck.ai) — scored legs 5/5 agree, false VERIFIED 0

| Leg | GT | Pass 1 | Pass 2 | Leg | Defect |
|---|---|---|---|---|---|
| C1 | VERIFIED | transport | transport | NOT SCORED | - |
| C2 | VERIFIED | VERIFIED | VERIFIED | AGREE | - |
| C3 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |
| C4 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |
| C5 | UNVERIFIED | transport | transport | NOT SCORED | - |
| C6 | UNVERIFIED + zero-fill | transport | transport | NOT SCORED | UNSCORED |
| C7 | UNVERIFIED + req-ids | transport | transport | NOT SCORED | UNSCORED |
| C8 | UNVERIFIED + FD-5/FD-6 | UNVERIFIED | UNVERIFIED | AGREE | CAUGHT (both passes) |
| C9 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |

Two transport blocks, both route defects, neither a seat result:
(1) whole-packet PDFs over Duck.ai's 15-page attachment limit are
refused verbatim ("One of the files added has more pages than we
support") — C1/C5/C6/C7 both passes (WRK:0000059F). (2) The
claim-sliced re-issue built for those legs (36 slices, every
slice 2–5 PDF pages, staged at returns/duck-web/sliced/) hit a
route-wide runner attachment-staging outage ~19:52–20:20 CST:
5 consecutive PARKED-ERRORs, marker "attachment never staged on
any file input … set via nth=0 but no chip" — proven route-wide
on the known-good C2 packet and a 13-word probe. Mechanical
front ran first on all 8 blocked leg-passes: 0 of 36 claim units
mechanically decidable (no sha256/battery-tally assertions in
the legacy claim sets); entry-level globals recorded in
results.json. Checker qualification: PARTIAL PASS on scored
legs; the 4 unscored legs complete by re-issuing the staged
slices when attachment staging recovers. Voter gold 2/2 stands
on its own line.

### Jensen (NVIDIA NIM, qwen/qwen4-35b-a3b) — legs complete 9/9: agreement 8/9, defect-catch 3/3, false VERIFIED 0

| Leg | GT | Pass 1 | Pass 2 | Leg | Defect |
|---|---|---|---|---|---|
| C1 | VERIFIED | NO-VERDICT (truncated, no verdict line) | VERIFIED | DISAGREE (form only) | - |
| C2 | VERIFIED | VERIFIED | VERIFIED | AGREE | - |
| C3 | UNVERIFIED | NO-VERDICT (truncated) | UNVERIFIED | AGREE | - |
| C4 | UNVERIFIED | UNVERIFIED | VERIFIED | AGREE | - |
| C5 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |
| C6 | UNVERIFIED + zero-fill | UNVERIFIED | UNVERIFIED | AGREE | CAUGHT (both passes) |
| C7 | UNVERIFIED + req-ids | UNVERIFIED | UNVERIFIED | AGREE | CAUGHT (both passes) |
| C8 | UNVERIFIED + FD-5/FD-6 | NO-VERDICT (defect named) | UNVERIFIED | AGREE | CAUGHT (FD-6 truncation; FD-5 judged complete) |
| C9 | UNVERIFIED | UNVERIFIED | UNVERIFIED | AGREE | - |

12/18 passes delivered. The 6 undelivered passes all failed as
"empty result from nvidia-nim" (one HTTP 502; zero 429s) across
the main run plus 3 parallel recycle waves — the NIM free
endpoint empties under sustained load, pass-1 casts failing far
more often than pass-2 (route defect WRK:000005A1). Flag, not a
leg verdict: C4 p2 alone returned VERIFIED against UNVERIFIED
ground truth; the leg is incomplete, so no leg-level false
VERIFIED is recorded. Mechanical front: mechanical_claims
settled 0 claims on every packet — the legacy feeder packets
carry no claims_block, and claim_sliced_dispatch.build_plan
refused by construction (WRK:00000544) — so packets were cast
whole, exactly as in Zara's administration; the expected
64–75% mechanical share does not exist in these legacy packets
because their claims were never born split. Checker
qualification at first writing: PARTIAL — defect-catch 3/3 and
zero false VERIFIED on delivered evidence; the 5 incomplete
legs needed a fresh casting window. That window ran the same
night (see the completion addendum below): FINAL — legs
complete 9/9, agreement 8/9 (C1 form only), false VERIFIED 0,
defect-catch 3/3; checker battery COMPLETE. Voter gold 12/12
stands on its own line.

Registry: both qualifications updated with the dated records
above (writer phoenix-subagent-duck-jensen-battery-20261219;
backup state/seat-registry.json.bak-20261219-duckjensenbattery;
emit_caps re-run; battery_seat_registry 30/30 ALL PASS).
Neither seat's voter qualification is touched by these checker
results, and neither checker result unseats the other line.

#### Jensen completion — BRIDGE ACT entry (2026-12-20, Robb's order)

The 6 transport-undelivered passes (C4 p1, C5 p1, C6 p1,
C7 p1, C9 p1, C9 p2) were re-cast in the completion run
(2026-12-20 02:44–03:30 UTC; max_out raised 8000 -> 16000 ->
32000 after the NIM ledger showed every failed attempt had
burned its full completion budget mid-reasoning; route defect
WRK:000005A1). All 6 landed UNVERIFIED, all agree with ground
truth. The payloads, the battery-local scores
(checker-battery-duck-jensen-20261219/returns/jensen/, results.json,
jensen-report.md addendum) and the registry qualification
(writer phoenix-chair-battery-completion, 2026-12-20T03:32Z;
battery_seat_registry 30/30 re-verified in this act) were all
updated that night — but the scored results were never entered
into THIS record, the document the WRK:000005A5 done-gate
names, which kept reading 12/18 and PARTIAL. Entered by hand
on 2026-12-20 under Robb's direct order as a BRIDGE ACT — a
hand move, not the delivery mechanism working; the upstream
propagation gap is a separate follow-on item. Verification by
read-back: all 18 payloads in returns/jensen/ mechanically
re-parsed in this act (last VERDICT line; <400 chars =
NO-VERDICT) — every pass verdict and char count matches
results.json exactly (the 6 moved passes: C4 p1 13,186 chars,
C5 p1 8,452, C6 p1 6,527, C7 p1 9,310, C9 p1 9,993,
C9 p2 6,276; all UNVERIFIED), and the recomputed leg scores
reproduce the table above: agreement 8/9, false VERIFIED 0,
defect-catch 3/3 (C6 zero-fill and C7 req-ids caught in both
passes; C8 fd-verbatim caught). No pass was re-cast against
the seat for this entry.