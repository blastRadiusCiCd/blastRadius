# GROK ROLLING BANK — 2026-12-18

## The order

Robb, main chat 2026-12-18 21:52 CST (tapped option + verbatim):
"Adopt the rolling bank and go hard." Condition, 21:53 CST:
"That has to bias something real and measurable."

The Grok $10.00/day cap is replaced by a ROLLING BANK,
effective 2026-12-18 21:52 CST. The bank is spent hard against
the board-drain bottleneck (intake outrunning drain; Grok's
leg is mandatory for a tally under Charter Amendment 5, and
Grok-absent sittings are the historical degenerate failure).

## Opening bank — derivation from the authoritative ledger

Source: ~/workspace/agent-system-notes/grok-seat/spend-ledger.tsv
(logged at the xai.py choke point; the only governing figure,
per the WRK:00000045 ruling in grok-feeder/spend.py).

| day | spend | accrual (10.00 − spend) |
|---|---|---|
| 2026-12-13 | $3.15 | +$6.85 |
| 2026-12-14 | $4.71 | +$5.29 |
| 2026-12-15 | $0.80 | +$9.20 |
| 2026-12-16 | $4.23 | +$5.77 |
| 2026-12-17 | $1.55 | +$8.45 |
| 2026-12-18 | $5.65 at strike time | +$4.35 |

OPENING BANK: $39.91, struck at 2026-12-18 21:52 CST (the
Dec 13–17 accruals sum to $35.57; the ordered opening includes
Dec 18's accrual through the strike hour). Going forward the
bank accrues per completed day from the open date:
bank += (10.00 − day_spend), floor 0.

## Mechanics (implemented at the enforcement point)

Enforcement point: grok-feeder/spend.py — daily_cap_status() /
daily_cap_allows(), the single choke consulted by
grok-feeder/caller.py's execution gate, the xai.py connector,
and the graph-dispatcher's cap readers.

- New: bank_installation() / bank_balance_usd() in spend.py.
  Bank state: ~/workspace/toolshop/GROK-BANK-STATE.json
  (installed 2026-12-18 21:56 CST: open_date 2026-12-18,
  opening_bank_usd 39.91). A bank file at a non-canonical path
  is read if present but never auto-created (synthetic/test
  contexts stay hermetic); a corrupt bank file is a named
  DailyCapError, fail-closed, same discipline as the cap.
- daily_cap_status() now reports bank_usd and ceiling_usd
  (= cap + bank at start of day); "reached" judges the day's
  effective spend against the CEILING. A day may spend past
  $10.00 while bank > 0; the hard stop is the bank exhausted.
  Underspend remains a defect (the bank exists to be spent
  against the bottleneck, not to grow).
- The flat $9.50 machinery brakes were re-pointed to the same
  ceiling: graph-dispatcher/checker_recycler.py and
  graph-dispatcher/grok_feed_drainer.py now hold a leg when
  today_usd >= ceiling_usd from the live status read.
- caller.py's refusal message and feeder.py's spend report
  now name the ceiling and the bank.

Batteries:
- battery_rolling_bank.py (new): 10/10 PASS — $14 day against
  bank $39.91 allowed (ceiling $49.91) and next-day bank
  $35.91; day at exactly bank+cap reached, day past refused;
  sub-$10 day accrues ($4.00 → $45.91); floor 0 after deep
  overspend; uninstalled bank = plain cap behavior; corrupt
  bank file fails closed; pre-open-date read sees bank 0.
- battery_grok_feed_drainer.py: 8/9 PASS. The one FAIL
  (checked-legs-not-eligible) is a live-state expectation,
  not this change: refeed call 2 and satisfiability call 2
  are eligible again because their claim files changed after
  their recorded checks (segment sha drift, verified from
  scan_eligibility's own reasons) — by the system's
  definition those claims are unchecked again. The brake
  cases pass under the ceiling contract (battery fakes
  updated to the new status shape).
- battery_checker_recycler.py: PASS (FAILURES: none).
- grok-feeder battery.py: 26/26 PASS (final run, exit 0).
  Two cases failed against the first cut and were fixed at
  the source in the same pass: CASE N (caller execution gate)
  and CASE O (checker-leg exemption) build temp cap/state
  fixtures — the bank initially resolved to the LIVE bank
  file in those contexts, leaking $39.91 of ceiling into a
  $30 fixture, and caller.py's refusal message had been
  reworded off the asserted "daily Grok cap reached" name.
  Fixes: bank resolution now follows the EFFECTIVE cap state
  file (argument, else the module's DAILY_CAP_STATE_FILE), so
  a re-pointed context carries its bank with it and never
  touches the live installation; the refusal message again
  opens "daily Grok cap reached:" with the ceiling/bank
  detail appended. battery_rolling_bank re-run after the
  fixes: 10/10; drainer battery 8/9 (same live-state case);
  recycler battery PASS.

## Caveat — accounting rule vs account credit

The bank is an ACCOUNTING rule over the spend ledger. Actual
xAI account credit is Robb's manual $5 fundings; the bank does
not create credit. If calls fail on credit, the failure
surfaces at the caller by name — never silently retried,
never reported as cap headroom.

## Pre-registered measurement (Robb's condition: the spend
must bias something real and measurable)

Baselines, tonight's records at the order (2026-12-18 ~21:52):
- Board queue: 238 votable items filed (queue grew ~+46 on
  the day against ~30 tallies).
- Pending votable: ~110 at the order; 87 per the convening
  log after session 34 (21:38 CST) — sessions are draining
  when Grok casts, stalling when he doesn't.
- Tallies: ~30/day baseline (sessions 30–33 mean 9.5
  items/session).
- Mean verdict latency: 38.7h (journalist manager-latency).
- Historical failure: sessions 18–28 were degenerate
  Grok-absent sittings (1-item NO-TALLY stretch).

TARGET: with sustained Grok availability under the bank, the
pending-votable slope turns negative within 48h of the order
(read: 2026-12-20 21:52 CST, from BOARD-CYCLE-STATE convening
records) and tallies/day rises above the ~30 baseline.

KILL CONDITION: if the 48h read shows the slope unbent,
bank spending pauses back to the old $10.00/day behavior
(bank suspended, flat cap judges) and the outcome is recorded
here — the spend moves the number or it stops.

## Go-hard actions (hardened paths only)

(a) Sittings: the board chain is live (session 35 in flight,
Grok r1/r2 ballots cast) and the feeder lane is loaded
(4 active graph-intake checker manifests under a live
feeder run-once). Sitting Grok legs assemble inside the
runner's packet factory; what the bank changes is that no
sitting or leg can cap-stall tonight — every Grok call now
gates against a $49.91 ceiling instead of $10.00, and the
recycler/drainer brakes ride the same ceiling.
(b) Rechecks: the grok_feed_drainer population (checker legs
whose claims are unchecked against current live evidence,
assembled only by packet_assembly + presend_join) — 16 legs
eligible at bank open; ALL 16 fed the same evening (three
drainer runs, 22:03–22:14 CST; canaries GENUINE, zero join
rejections; eligibility rescan after: 0 eligible remaining,
18 checked). Drainer spend: $0.236 total. Day's Grok spend
at the last read: $5.973 of the $49.91 ceiling. Full leg
list, verdicts, and per-leg costs: the drainer ledger,
state/grok-feed-drainer.jsonl.
(c) Verification legs: Grok takes only the legs the hardened
path designates as his (the GATE_CLAIMS recheck population —
Phoenix-built gate repairs; Grok authored none of them).
Tonight's build two-call pairs (ymfm host, registry bypass,
WRK:000003D9, born-measured, WRK:000003D5) belong to
Cami/ChatGPT under checker independence and are NOT
Grok-fed; they stay on the phone-home queue.

All spend logs through the existing ledger choke point
(xai.py → spend-ledger.tsv).

## Two-call check (RULE-PHX-006)

Cami (default bench) attempted 2026-12-18 ~22:10 CST via
gemini_call.py: HTTP 429 across the fallback chain —
throttle-dark, no verdict produced or claimed. Fallback per
the rule: both calls staged to the ChatGPT web seat via
webseat_mcp stage-phone-home — ph-gpt-web-rollingbank-
20261218-r1 (critique) and -r2 (verification), packets in
~/workspace/agent-system-notes/toolshop/rolling-bank-check/.
Returns are owed to the chair's phone-home servicing; the
check does not count as returned until both land and are
dispositioned in this record. Grok was not used as a checker
(he cannot check the rule that governs his own spend).

Work item: WRK:00000469. Board filing (last step):
GROK-ROLLING-BANK-KEEP-OR-CHANGE-20261218.

## Utilization note — claim-set derivation landed (WRK:00000429, 2026-12-18 late evening CST)

The utilization push (WRK:00000479) named the blocker: Grok's lawful classes were drained while 46 checker legs and the 8 ASSUMPTION joins could not route to him for lack of recorded claim sets. That blocker is removed for the legs:

- Claim sets for all 25 remainder gates were derived mechanically from the repair records by `claim_derivation.py` (graph-dispatcher) and registered in `gate-claims-derived.json`, merged under the static GATE_CLAIMS by packet_assembly (36 sets total).
- Eligibility (grok_feed_drainer.scan_eligibility): before — 0 eligible / 46 unfeedable / 18 checked; after — **46 eligible / 0 unfeedable / 18 checked**. The drainer's standing runs now have a feedable class beyond board ballots and the original 18.
- Canary proof: adhocwrites call 1 fed through the drainer, presend join PASS, GENUINE merits verdict returned, cost $0.02433685 (day spend after the canary: $6.8168 against the $49.91 ceiling — the bank's constraint is now feeder throughput, not eligibility).
- The 8 ASSUMPTION joins' claim sets are derived and staged in `join-claim-records.json`; registration is held only on the packet-generation cycle-2 repair still editing the registration path — `python3 claim_derivation.py register-joins` completes it when that repair lands. No producer routes join legs to Grok yet, so join eligibility becomes feedable the moment a producer exists; the claim sets no longer block it.
- Battery: battery_claim_derivation.py 8/8 ALL PASS. Full record: RECYCLERS-2026-12-18.md, WRK:00000429 section.

## Utilization note — join registration completed (WRK:00000429 follow-on, 2026-12-18 23:52 CST)

The hold named above is cleared. The packet-generation cycle-2 repair landed (WRK:0000047F Done, batteries 63/63 + 55 ALL PASS; PACKET-GENERATION-2026-12-18.md cycle-2 disposition), its files verified settled, and the registration ran exactly as prescribed: `python3 claim_derivation.py register-joins`.

- All 8 ASSUMPTION join claim sets are now REGISTERED in packet-register.json through packet_generation.ensure_registered (each returned recycled=true): JOIN:00000008 seat-health-composition, JOIN:00000009 board-watchdog-composition, JOIN:00000010 daemon-health-dispatcher, JOIN:00000011 daemon-health-drive-worker, JOIN:00000012 daemon-health-flare, JOIN:00000013 daemon-health-graph-writer, JOIN:00000014 daemon-health-journalist, JOIN:00000015 daemon-health-session-feed.
- Read-back verification per join: the register's claims_block is byte-identical to the staged derivation in join-claim-records.json; registered_at 2026-12-19T05:52:34Z–05:52:35Z; registered_from names the WRK:00000429 derivation.
- Post-registration eligibility (grok_feed_drainer.scan_eligibility, run after the registration): 58 eligible / 0 unfeedable / 6 checked — all gate family. The scan enumerates gate legs only, so the join family reads **0 eligible / 0 checked**: exactly the routing gap named in the earlier note — no producer routes join legs to Grok yet. The claim sets no longer block anything; the missing piece is a producer, a separate named gap. No join leg was fed in this task.
- WRK:00000429 done-gate: clause 1 (mechanical claim-set derivation and registration) is now fully satisfied including the joins. Clause 2 — disposition of the checker two-call critique findings on the recycler in the design record — REMAINS OPEN (outside the derivation build's scope and this task's scope); the row stays In progress on that clause alone, recorded on the row's scope_note.

## Two-call check COMPLETE — both calls UNSOUND (2026-12-19 evening CST, chair phone-home pass on Robb's direct order 19:19 CST)

The rolling-bank two-call check (owed since 2026-12-18) is closed. State found: call 2's gpt-web return was junk ("packet not attached" — the upload never staged) and call 1's filed return was a FOREIGN return (packet-generation claims, zero bank content — job-key contamination at the filing seam). Both legs were re-driven. Route history: Chad's attachment route is quota-dead tonight (free-tier upload cap; set_input_files lands but no chip renders, proven on fresh and continued threads); Pilot's runner route has no stored session and his app-drive parks newchat-anchor (the Copilot app's Ctrl+N no longer yields the home band — the flip-chat finisher hit the same park all evening); Jensen returns empty (reasoning burn), Tom's runner session is signed out (return quarantined as junk), Cami/Elon 429, Flare/Cloud neuron tank exhausted, Luna's relay returned a foreign job's result (killed, never filed). Both legs landed on **rhea** (OpenRouter, gold-PASS 2026-12-19) at max-out 24000, as independent calls on the two distinct packets. Same-seat caveat recorded: the original design also assigned both calls to one seat (gpt-web).

- Call 1 CRITIQUE (packet sha beb534f5…, return returns/ph-gpt-web-rollingbank-20261218-r1b.txt, collected DONE): **VERDICT: UNSOUND** — CONFIRMED-DEFECT ×2 (below), CONCERN ×2 (canonical-path auto-create hermeticity; day-one effective-vs-plain accrual mismatch), C1/C3/C4 CLEAR, C5/C6 not verifiable from the packet's snippet.
- Call 2 VERIFICATION (packet sha 3882cd94…, the pilot staging of record, return returns/ph-pilot-web-rollingbank-20261218-r2.txt, collected DONE): **VERDICT: UNSOUND** — C1 CLEAR, **C2 CONFIRMED-DEFECT**, C3/C4 CLEAR, C5/C6 CLEAR on battery evidence.

**The defect (both calls, independently):** `bank_balance_usd` double-counts the open date and floors only at the end of the window. (a) BANK_OPENING_USD 39.91 already contains Dec 18's underspend (Dec 13–18 per the module comment), yet the accrual loop starts at cursor = open_day and adds Dec 18 again for every read day after Dec 18 — the bank at start of Dec 19 reads $44.26 instead of $39.91, a standing +$4.35 phantom in every ceiling from Dec 19 onward. (b) The floor is applied once at the end (`return max(0.0, balance)`), not carried per day, so a deep overspend silently taxes later underspend before the bank can go positive again, contradicting C2's "the carried balance is floored at 0."

**Fold:** the check does NOT verify the build. WRK:00000469 stays In progress; the defect is filed as its own work item (recycler: defect diverted to the owning stage — spend.py bank accrual) with the fix and re-check as its done-gate. All three stagings retired (gpt r1b, pilot r2, tom r2 — tom's annotated superseded-by-reassignment); no rollingbank staging remains pending. The original contaminated r1 return and the junk r2 return stay on file under their original names as the contamination evidence.

## Fix landed — WRK:000005C3 (2026-12-19 21:0x CST, Robb's direct order: work it now, not just file it)

Both CONFIRMED-DEFECTs fixed at the source in grok-feeder/spend.py `bank_balance_usd` (pre-fix file kept as spend.py.bak-20261219-rollingbankfix):
- (a) Open-date double-count: the accrual loop now starts the day AFTER the open date — the opening $39.91 already contains Dec 18's accrual through the strike hour, so Dec 18 never accrues twice. Bank at start of Dec 19 reads $39.91 exactly (old code: $43.179412 at the final ledger values; the phantom is the open date's re-added accrual — $4.35 at the strike-time figure the check used).
- (b) Per-day floor: the carried balance floors at 0 after EACH day's accrual, so a deep overspend no longer taxes later underspend (C2's "the carried balance is floored at 0").

Proof: battery_rolling_bank.py rewritten to the ratified semantics (action days moved to post-open days; new case H pins the phantom, new case I pins per-day vs end-only flooring) — 13/13 PASS. Independent recompute: raw TSV day sums join spend.today_usd exactly for Dec 13–19; Dec 13–17 accruals $35.568040 + strike accrual $4.35 = the struck opening (record's rounded table: $35.57 + $4.35); projected bank at start of Dec 20 = $24.998987 at the fix read. Corrected live figures at the fix read (~21:05 CST): today (Dec 19) spend $24.911013, bank $39.91, ceiling $49.91 (NOT the $53.179412 quoted earlier tonight), headroom $24.998987, reached False.

Re-check (RULE-PHX-006): packets rebuilt against the fixed code (rolling-bank-check/recheck-20261219/: call1-critique, call2-verification, same C1–C6 set with C2 restated) and fed to two independent seats — Jensen (critique) and Vega (verification). Neither landed on transport: Jensen returned NVIDIA NIM "empty result" on 4 attempts (the WRK:000005A1 class), Vega echoed once (echo-parked, never a verdict) then hit Groq HTTP 429 rate limits on 3 attempts (her org quota is shared and hot tonight). Rhea, who landed both original calls, is cap-clocked until 2026-12-20 18:00 CST. The re-check is therefore NOT returned: WRK:00000469 and WRK:000005C3 stay In progress; the re-check remains owed — first window is Rhea's cap reset, or Jensen/Vega transport recovery, whichever lands first.