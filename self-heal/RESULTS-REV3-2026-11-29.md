# RESULTS — backlog batteries vs REV3 drafts, 2026-11-29

This file covers the backlog battery run against a REV3 draft. (The graph evidence gate closed at REV2 with a checker PASS and has no REV3.)

---

## battery_self_heal.py vs SELFHEAL-BINDINGS-DRAFT-REV3-2026-11-29.md

**Score: 13 PASS / 0 FAIL / 0 SKIP** (exit 0; score reproduces on three consecutive re-runs). Case count rose 10 → 13 (three cases added from the REV3 battery spec).

### Retargeting change
- The battery embeds the draft code as a `SELF_HEAL_CODE` constant (it does not read the markdown). The constant was replaced with the largest python block extracted from `SELFHEAL-BINDINGS-DRAFT-REV3-2026-11-29.md`.

### Cases added (from the REV3 battery spec)
1. **`ledger_corruption_preserves_caps` — PASS.** Heals a fingerprint to the cap (attempts=2) and escalates, then overwrites the primary ledger with truncated JSON (`{`). A fresh healer recovers the entry from the last-known-good snapshot with `heal_attempts == 2` and `escalated == True` intact, and a further `attempt_heal` returns `no_op` ("already escalated") with zero fires. This is the proof the REV2 checker required for F2 (its Call 2 named the missing case). The run's log shows the designed behavior: forensic `.corrupt.<timestamp>` backup, then "State recovered from last-known-good snapshot" at ERROR.
2. **`ledger_unrecoverable_refuses_heal` — PASS.** Primary ledger and snapshot both contain invalid JSON: the ledger enters unrecoverable mode (`ledger.unrecoverable is True`) and `attempt_heal` returns `refuse` with "unrecoverable ledger state" in the reason, with zero fires — the fail-closed half of the REV3 F2 semantics (no silent reset to empty state).
3. **`concurrent_heal_attempts_lock_prevents_overheal` — PASS.** The ledger is seeded at attempts=1; two threads construct separate healers against the same ledger file and call `attempt_heal` concurrently. Exactly one fire occurs in total and the final persisted `heal_attempts` is exactly 2 (the cap). This is the concurrency proof the REV2 checker marked UNVERIFIED for F3 (its Call 2 named this exact case). The case passed on the initial run and on three consecutive full-battery re-runs.

### Run output
```
PASS false_block_clears_on_probe_ok
PASS probe_agrees_with_flag
PASS cap_escalation
PASS self_guard
PASS rate_limit_flag_order_and_refusal
PASS unlisted_non_rate_limit_flag_refused
PASS unlisted_flag_refused
PASS job_not_in_allowed_jobs
PASS fire_fn_raises_attempt_consumed
PASS ledger_persistence
PASS ledger_corruption_preserves_caps
PASS ledger_unrecoverable_refuses_heal
PASS concurrent_heal_attempts_lock_prevents_overheal
BATTERY self-healing-bindings: 13/13 PASS
```

### Genuine REV3 defects found
None.
