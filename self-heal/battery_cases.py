# Intake assembly note: the code under test is read from the
# sibling entry file (the exact bytes this battery verified);
# all cases and assertions are unchanged from the author battery.
# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted. Do not name any person or AI system as author anywhere.
# RETARGETED 2026-11-29: SELF_HEAL_CODE below is the code extracted from
# SELFHEAL-BINDINGS-DRAFT-REV2-2026-11-29.md; the unlisted-flag cases are
# corrected to the REV2 "refuse" behavior, test_unlisted_flag_refused was
# added per the REV2 FIX-NOTES, and the fire-failure case now expects the
# REV2 claim-before-fire attempt semantics. See RESULTS-REV2-2026-11-29.md.
# RETARGETED 2026-11-29 to SELFHEAL-BINDINGS-DRAFT-REV3-2026-11-29.md:
# SELF_HEAL_CODE replaced with the REV3 code block, and the three REV3
# battery-spec cases added (ledger_corruption_preserves_caps,
# ledger_unrecoverable_refuses_heal,
# concurrent_heal_attempts_lock_prevents_overheal). See
# RESULTS-REV3-2026-11-29.md.
import sys
import tempfile
import importlib.util
import traceback
from pathlib import Path


SELF_HEAL_CODE = (Path(__file__).parent / "self_heal.py").read_text(encoding="utf-8")


def test_false_block_clears_on_probe_ok(tmp_path: Path, mod):
    ledger_path = tmp_path / "ledger1.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", "gmail_connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    fired = []
    def probe_ok(): return True
    def fire(j): fired.append(j)
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="connector",
        state_fingerprint="connector:stale-auth:001"
    )
    if r.action != "heal":
        raise AssertionError(f"action={r.action}")
    if len(fired) != 1 or fired[0] != "sync_job":
        raise AssertionError(f"fire calls={len(fired)}")
    entry = healer.ledger.get("connector", "connector:stale-auth:001")
    if not entry or entry.heal_attempts != 1:
        raise AssertionError(f"heal_attempts={entry.heal_attempts if entry else None}")


def test_probe_agrees_with_flag(tmp_path: Path, mod):
    ledger_path = tmp_path / "ledger2.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    fired = []
    def probe_bad(): return False
    def fire(j): fired.append(j)
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_bad,
        fire_fn=fire,
        blocker_id="connector",
        state_fingerprint="connector:real-down:002"
    )
    if r.action != "no_op":
        raise AssertionError(f"action={r.action}")
    if not r.reason.startswith("probe confirms real block"):
        raise AssertionError(f"reason={r.reason}")
    if len(fired) != 0:
        raise AssertionError("fire was called")
    entry = healer.ledger.get("connector", "connector:real-down:002")
    if entry and entry.heal_attempts != 0:
        raise AssertionError(f"heal_attempts={entry.heal_attempts}")


def test_cap_escalation(tmp_path: Path, mod):
    ledger_path = tmp_path / "ledger3.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    def probe_ok(): return True
    def fire(j): pass
    fp = "connector:stale-auth:003"
    blocked_flag = "connector_not_connected"
    b_id = "connector"
    for _ in range(2):
        r = healer.attempt_heal(blocked_flag, "sync_job", "phone_main_loop", probe_ok, fire, b_id, fp)
        if r.action != "heal":
            raise AssertionError(f"early action was {r.action}")
    entry = healer.ledger.get(b_id, fp)
    if not entry or entry.heal_attempts != 2:
        raise AssertionError(f"after two heals attempts={entry.heal_attempts if entry else 0}")
    r3 = healer.attempt_heal(blocked_flag, "sync_job", "phone_main_loop", probe_ok, fire, b_id, fp)
    if r3.action != "escalate" or not r3.escalated:
        raise AssertionError(f"third sighting: action={r3.action} escalated={r3.escalated}")
    r4 = healer.attempt_heal(blocked_flag, "sync_job", "phone_main_loop", probe_ok, fire, b_id, fp)
    if r4.action != "no_op":
        raise AssertionError(f"fourth sighting: action={r4.action}")
    for _ in range(2):
        healer.attempt_heal(blocked_flag, "sync_job", "phone_main_loop", probe_ok, fire, b_id, fp)
    entry = healer.ledger.get(b_id, fp)
    if entry.heal_attempts > 2:
        raise AssertionError(f"attempts exceeded 2: {entry.heal_attempts}")
    if not entry.escalated:
        raise AssertionError("escalated flag not set")


def test_self_guard(tmp_path: Path, mod):
    ledger_path = tmp_path / "ledger4.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    def probe_ok(): return True
    def fire(j): pass
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="phone_main_loop",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="connector",
        state_fingerprint="self-test"
    )
    if r.action != "refuse_self":
        raise AssertionError(f"action={r.action}")


def test_rate_limit_flag_order_and_refusal(tmp_path: Path, mod):
    ledger_path1 = tmp_path / "ledger5a.json"
    config1 = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer1 = mod.SelfHealer(config1, ledger_path1)
    def probe_ok(): return True
    def fire(j): pass
    flag429 = "provider_429_too_many_requests"
    # CORRECTED for REV2: the wave-3 draft asserted (crashed) on unlisted
    # flags before the rate-limit check; REV2 returns a "refuse" result for
    # any unlisted flag (decision table), so an unlisted 429-class flag is
    # refused as unlisted, without any exception.
    r1 = healer1.attempt_heal(
        blocked_flag=flag429,
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="provider",
        state_fingerprint="rate-001"
    )
    if r1.action != "refuse" or "unlisted flag" not in r1.reason:
        raise AssertionError(f"unlisted 429-class flag: expected refuse/unlisted, got {r1.action} ({r1.reason})")
    ledger_path2 = tmp_path / "ledger5b.json"
    config2 = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", flag429],
    )
    healer2 = mod.SelfHealer(config2, ledger_path2)
    r = healer2.attempt_heal(
        blocked_flag=flag429,
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="provider",
        state_fingerprint="rate-001"
    )
    if r.action != "refuse_rate_limit":
        raise AssertionError(f"expected refuse_rate_limit, got {r.action}")


def test_unlisted_non_rate_limit_flag_refused(tmp_path: Path, mod):
    # CORRECTED for REV2: the wave-3 case expected the draft's crashing
    # assert; REV2 returns SelfHealResult("refuse", "unlisted flag: ...")
    # per the decision table (wave-3 review BLOCKER, REV2 FIX-NOTES).
    ledger_path = tmp_path / "ledger6.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    def probe_ok(): return True
    def fire(j): pass
    r = healer.attempt_heal(
        blocked_flag="some_random_unlisted_non_rate_flag",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="foo",
        state_fingerprint="bar"
    )
    if r.action != "refuse":
        raise AssertionError(f"action={r.action}")
    if "unlisted flag" not in r.reason.lower():
        raise AssertionError(f"wrong reason: {r.reason}")


def test_unlisted_flag_refused(tmp_path: Path, mod):
    # ADDED per the REV2 FIX-NOTES ("Battery never exercised invalid-flag
    # path: FIXED (added test_unlisted_flag_refused)"); fixture values are
    # the ones named in the REV2 draft's battery spec.
    ledger_path = tmp_path / "ledger6b.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", "gmail_connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    r = healer.attempt_heal(
        blocked_flag="unknown_flag_not_in_list",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=lambda: True,
        fire_fn=lambda j: None,
        blocker_id="unknown",
        state_fingerprint="test-unlisted"
    )
    if r.action != "refuse":
        raise AssertionError(f"action={r.action}")
    if "unlisted flag" not in r.reason:
        raise AssertionError(f"reason={r.reason}")


def test_job_not_in_allowed_jobs(tmp_path: Path, mod):
    ledger_path = tmp_path / "ledger7.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    def probe_ok(): return True
    def fire(j): pass
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="unknown_job_not_allowed",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=fire,
        blocker_id="connector",
        state_fingerprint="fp7"
    )
    if r.action != "refuse":
        raise AssertionError(f"action={r.action}")


def test_fire_fn_raises_attempt_consumed(tmp_path: Path, mod):
    # CORRECTED for REV2: the wave-3 case expected a failed fire to burn
    # zero attempts (the old code recorded the attempt only after a
    # successful fire). REV2 claims the attempt slot atomically BEFORE
    # firing (try_record_heal) — that ordering is the concurrency BLOCKER
    # fix in the REV2 FIX-NOTES, since claiming after the fire cannot
    # guarantee the cap under parallel healers. A failed fire therefore
    # consumes the attempt: action is still "error", attempts == 1.
    ledger_path = tmp_path / "ledger8.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    def probe_ok(): return True
    def bad_fire(j): raise RuntimeError("boom")
    fp = "connector:fire-raises-test"
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=bad_fire,
        blocker_id="connector",
        state_fingerprint=fp
    )
    if r.action != "error":
        raise AssertionError(f"action={r.action}")
    entry = healer.ledger.get("connector", fp)
    if not entry or entry.heal_attempts != 1:
        raise AssertionError(f"attempts after failed fire = {entry.heal_attempts if entry else None}, expected 1 (slot claimed before fire)")


def test_persistence(tmp_path: Path, mod):
    ledger_path = tmp_path / "shared_ledger.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected"],
    )
    def probe_ok(): return True
    def fire(j): pass
    fp = "connector:persist-test"
    healer1 = mod.SelfHealer(config, ledger_path)
    healer1.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop", probe_ok, fire, "connector", fp)
    healer1.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop", probe_ok, fire, "connector", fp)
    healer1.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop", probe_ok, fire, "connector", fp)
    healer2 = mod.SelfHealer(config, ledger_path)
    entry = healer2.ledger.get("connector", fp)
    if not entry or entry.heal_attempts != 2 or not entry.escalated:
        raise AssertionError(f"persistence failed: attempts={entry.heal_attempts if entry else None}, escalated={entry.escalated if entry else None}")



def test_ledger_corruption_preserves_caps(tmp_path: Path, mod):
    # ADDED for REV3 (F2 fix proof; REV3 battery spec
    # test_ledger_corruption_preserves_caps). Heal to the cap, escalate,
    # then corrupt the primary ledger file: a fresh healer must recover
    # heal_attempts == 2 and escalated == True from the last-known-good
    # snapshot, and must not fire again.
    import threading  # noqa: F401  (kept local imports uniform)
    ledger_path = tmp_path / "ledger9.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", "gmail_connector_not_connected"],
    )
    healer = mod.SelfHealer(config, ledger_path)
    fp = "connector:corruption-test:001"
    def probe_ok(): return True
    def fire(j): pass
    for _ in range(2):
        healer.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop",
                            probe_ok, fire, "connector", fp)
    healer.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop",
                        probe_ok, fire, "connector", fp)
    entry = healer.ledger.get("connector", fp)
    if not entry or entry.heal_attempts != 2 or entry.escalated is not True:
        raise AssertionError(f"pre-corruption state wrong: attempts={entry.heal_attempts if entry else None}, escalated={entry.escalated if entry else None}")
    with open(ledger_path, "w") as f:
        f.write("{")  # truncated invalid JSON
    healer2 = mod.SelfHealer(config, ledger_path)
    entry2 = healer2.ledger.get("connector", fp)
    if entry2 is None:
        raise AssertionError("entry lost after corruption (caps did not survive)")
    if entry2.heal_attempts != 2:
        raise AssertionError(f"heal_attempts after recovery = {entry2.heal_attempts}, expected 2")
    if entry2.escalated is not True:
        raise AssertionError("escalated flag lost after corruption recovery")
    fired = []
    def counting_fire(j): fired.append(j)
    r = healer2.attempt_heal("connector_not_connected", "sync_job", "phone_main_loop",
                             probe_ok, counting_fire, "connector", fp)
    if r.action != "no_op":
        raise AssertionError(f"post-recovery action={r.action}, expected no_op")
    if "already escalated" not in r.reason:
        raise AssertionError(f"post-recovery reason={r.reason}")
    if len(fired) != 0:
        raise AssertionError("fire called after recovery despite cap+escalation")


def test_ledger_unrecoverable_refuses_heal(tmp_path: Path, mod):
    # ADDED for REV3 (F2 fail-closed proof; REV3 battery spec
    # test_ledger_unrecoverable_refuses_heal). Both the primary ledger
    # and the snapshot are corrupt: the ledger must enter unrecoverable
    # mode and attempt_heal must refuse every call without firing.
    ledger_path = tmp_path / "ledger10.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", "gmail_connector_not_connected"],
    )
    with open(ledger_path, "w") as f:
        f.write("invalid json")
    snapshot = ledger_path.with_name(f"{ledger_path.stem}.good.json")
    with open(snapshot, "w") as f:
        f.write("also invalid")
    healer = mod.SelfHealer(config, ledger_path)
    if healer.ledger.unrecoverable is not True:
        raise AssertionError("ledger not in unrecoverable mode after dual corruption")
    fired = []
    def probe_ok(): return True
    def counting_fire(j): fired.append(j)
    r = healer.attempt_heal(
        blocked_flag="connector_not_connected",
        blocked_job_id="sync_job",
        caller_job_id="phone_main_loop",
        probe_fn=probe_ok,
        fire_fn=counting_fire,
        blocker_id="connector",
        state_fingerprint="test-unrecoverable"
    )
    if r.action != "refuse":
        raise AssertionError(f"action={r.action}, expected refuse")
    if "unrecoverable ledger state" not in r.reason:
        raise AssertionError(f"reason={r.reason}")
    if len(fired) != 0:
        raise AssertionError("fire called in unrecoverable mode")


def test_concurrent_heal_attempts_lock_prevents_overheal(tmp_path: Path, mod):
    # ADDED for REV3 (F3 proof; REV3 battery spec
    # test_concurrent_heal_attempts_lock_prevents_overheal). Seed the
    # ledger at attempts=1, then run two healers concurrently against
    # the same ledger file: exactly one fire may occur and the final
    # persisted attempts must be exactly 2 (the cap).
    import threading
    ledger_path = tmp_path / "ledger11.json"
    config = mod.SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_job"],
        healable_flags=["connector_not_connected", "gmail_connector_not_connected"],
    )
    fp = "connector:concurrent-test"
    fired = [0]
    def probe_ok(): return True
    def counting_fire(j): fired[0] += 1
    healer_seed = mod.SelfHealer(config, ledger_path)
    healer_seed.ledger.record_heal_attempt("connector", fp)
    entry_seed = healer_seed.ledger.get("connector", fp)
    if not entry_seed or entry_seed.heal_attempts != 1:
        raise AssertionError(f"seed attempts={entry_seed.heal_attempts if entry_seed else None}, expected 1")
    def concurrent_call():
        h = mod.SelfHealer(config, ledger_path)
        h.attempt_heal(
            blocked_flag="connector_not_connected",
            blocked_job_id="sync_job",
            caller_job_id="phone_main_loop",
            probe_fn=probe_ok,
            fire_fn=counting_fire,
            blocker_id="connector",
            state_fingerprint=fp
        )
    t1 = threading.Thread(target=concurrent_call)
    t2 = threading.Thread(target=concurrent_call)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    if fired[0] != 1:
        raise AssertionError(f"total fires={fired[0]}, expected exactly 1")
    final = mod.SelfHealer(config, ledger_path)
    entry = final.ledger.get("connector", fp)
    if not entry or entry.heal_attempts != 2:
        raise AssertionError(f"final attempts={entry.heal_attempts if entry else None}, expected 2")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmpdirname:
        tmp_path = Path(tmpdirname)
        self_heal_py = tmp_path / "self_heal.py"
        self_heal_py.write_text(SELF_HEAL_CODE, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("self_heal", str(self_heal_py))
        self_heal_mod = importlib.util.module_from_spec(spec)
        sys.modules["self_heal"] = self_heal_mod
        spec.loader.exec_module(self_heal_mod)

        cases = [
            ("false_block_clears_on_probe_ok", test_false_block_clears_on_probe_ok),
            ("probe_agrees_with_flag", test_probe_agrees_with_flag),
            ("cap_escalation", test_cap_escalation),
            ("self_guard", test_self_guard),
            ("rate_limit_flag_order_and_refusal", test_rate_limit_flag_order_and_refusal),
            ("unlisted_non_rate_limit_flag_refused", test_unlisted_non_rate_limit_flag_refused),
            ("unlisted_flag_refused", test_unlisted_flag_refused),
            ("job_not_in_allowed_jobs", test_job_not_in_allowed_jobs),
            ("fire_fn_raises_attempt_consumed", test_fire_fn_raises_attempt_consumed),
            ("ledger_persistence", test_persistence),
            ("ledger_corruption_preserves_caps", test_ledger_corruption_preserves_caps),
            ("ledger_unrecoverable_refuses_heal", test_ledger_unrecoverable_refuses_heal),
            ("concurrent_heal_attempts_lock_prevents_overheal", test_concurrent_heal_attempts_lock_prevents_overheal),
        ]
        passes = 0
        total = len(cases)
        for name, func in cases:
            try:
                with tempfile.TemporaryDirectory(dir=tmp_path) as test_dir:
                    func(Path(test_dir), self_heal_mod)
                print(f"PASS {name}")
                passes += 1
            except Exception as e:
                detail = str(e)
                print(f"FAIL {name}: {detail}")
        print(f"BATTERY self-healing-bindings: {passes}/{total} PASS")
        sys.exit(0 if passes == total else 1)
