import json
import logging
import sys
import fcntl
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("self_heal")

# ----------------------------------------------------------------------
# DESIGN (embedded for review)
# ----------------------------------------------------------------------
# Config Schema
#   allowed_jobs: List[str]          - allowlist; only these sibling jobs may be healed
#   healable_flags: List[str]        - named connector-state flags only
#   rate_limit_patterns: List[str]   - never heal 429 / rate-limit class flags
#
# Decision Table (flag x probe x attempts -> action)
#   flag not in healable_flags                    → refuse
#   matches rate_limit_patterns                   → refuse_rate_limit (never retry)
#   caller_job_id == blocked_job_id               → refuse_self (log only; self-guard)
#   attempts >= 2 and already escalated           → no_op
#   attempts == 2                                 → escalate (once per fingerprint)
#   attempts < 2 and probe_fn() is False         → no_op (probe agrees with flag; real block)
#   attempts < 2 and probe_fn() is True          → heal (exactly one fire, increment attempt)
#
# Blocker Ledger Format (JSON array, one object per unique sighting)
#   {
#     "blocker_id": str,           # e.g. "gmail"
#     "state_fingerprint": str,    # unique per observed blocker state
#     "escalated": bool,
#     "heal_attempts": int,        # capped at 2
#     "last_action_at": str        # ISO8601
#   }
#   Primary key for ledger = (blocker_id, state_fingerprint).
#   Never re-escalate the same key.
#
# Safety Invariants (asserted by battery)
#   - healable_flags membership enforced
#   - rate-limit class never healed
#   - self-guard never bypassed
#   - heal_attempts never exceeds 2
#   - escalate happens at most once per fingerprint
#   - probe-ok + fire is exactly one call
#   - real-block (probe agrees) burns zero attempts
#
# Recovery Semantics (REV3, implements R1 for F2 MAJOR)
#   Every successful save also refreshes a last-known-good snapshot beside
#   the ledger (e.g. <name>.good.json), written atomically (temp file + rename)
#   after the primary save succeeds.
#   On load failure of the primary file: keep the forensic .corrupt.<timestamp>
#   rename as before, then attempt recovery from the last-known-good snapshot.
#   If the snapshot parses, restore its entries (heal_attempts and escalated
#   intact), log at ERROR that state was recovered from the snapshot and at
#   what snapshot time, and continue operating with the restored caps.
#   If no snapshot exists or the snapshot also fails to parse: FAIL CLOSED.
#   The ledger enters an unrecoverable-state mode in which attempt_heal returns
#   SelfHealResult("refuse", reason naming the unrecoverable ledger state) for
#   every call, and no heal ever fires, until an operator restores a valid
#   ledger. A silent reset to empty state must be impossible in the code.
#   caps survive a single-file corruption via the snapshot; total state loss
#   refuses all healing rather than resetting caps.

@dataclass
class LedgerEntry:
    blocker_id: str
    state_fingerprint: str
    escalated: bool = False
    heal_attempts: int = 0
    last_action_at: str = None

    def to_dict(self):
        d = asdict(self)
        if not d["last_action_at"]:
            d["last_action_at"] = datetime.utcnow().isoformat() + "Z"
        return d

    @classmethod
    def from_dict(cls, d: dict):
        return cls(**d)


class BlockerLedger:
    def __init__(self, path: Path):
        self.path = path
        self.lock_path = path.with_suffix(".lock")
        self.entries: Dict[tuple, LedgerEntry] = {}
        self.unrecoverable = False
        self._load()

    @contextmanager
    def _lock(self, save: bool = True):
        self.lock_path.touch(exist_ok=True)
        with open(self.lock_path, "r+") as lock_file:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            try:
                self._load()
                yield
                if save and not self.unrecoverable:
                    self._save()
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    def _get_snapshot_path(self) -> Path:
        return self.path.with_name(f"{self.path.stem}.good.json")

    def _atomic_write(self, target: Path, data: list):
        tmp = target.with_suffix(".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            tmp.rename(target)
        except Exception:
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            raise

    def _load(self):
        self.entries = {}
        self.unrecoverable = False
        snapshot_path = self._get_snapshot_path()
        if not self.path.exists():
            if snapshot_path.exists():
                if self._try_load(snapshot_path, is_snapshot=True):
                    return
            return
        if self._try_load(self.path, is_snapshot=False):
            return
        self._backup_corrupt()
        if snapshot_path.exists() and self._try_load(snapshot_path, is_snapshot=True):
            mtime = snapshot_path.stat().st_mtime
            snap_time = datetime.utcfromtimestamp(mtime).isoformat() + "Z"
            logger.error("State recovered from last-known-good snapshot (snapshot time: %s)", snap_time)
            return
        self.unrecoverable = True
        logger.error("Unrecoverable ledger state: both primary and snapshot invalid. All healing refused until manual restore.")

    def _try_load(self, path: Path, is_snapshot: bool) -> bool:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("Ledger data must be a list")
            self.entries = {}
            for item in data:
                e = LedgerEntry.from_dict(item)
                key = (e.blocker_id, e.state_fingerprint)
                self.entries[key] = e
            return True
        except Exception as exc:
            if is_snapshot:
                logger.error("Snapshot corrupt: %s", exc)
            return False

    def _backup_corrupt(self):
        timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        backup_path = self.path.with_name(f"{self.path.name}.corrupt.{timestamp}")
        try:
            self.path.rename(backup_path)
            logger.info("Corrupt ledger backed up to %s", backup_path)
        except Exception as rename_exc:
            logger.error("Failed to backup ledger: %s", rename_exc)

    def _save(self):
        if self.unrecoverable:
            return
        data = [e.to_dict() for e in self.entries.values()]
        try:
            self._atomic_write(self.path, data)
            snapshot_path = self._get_snapshot_path()
            self._atomic_write(snapshot_path, data)
        except Exception:
            logger.exception("ledger save failed")

    def get(self, blocker_id: str, fingerprint: str) -> Optional[LedgerEntry]:
        key = (blocker_id, fingerprint)
        with self._lock(save=False):
            if self.unrecoverable:
                return None
            entry = self.entries.get(key)
            if entry:
                return LedgerEntry(
                    blocker_id=entry.blocker_id,
                    state_fingerprint=entry.state_fingerprint,
                    escalated=entry.escalated,
                    heal_attempts=entry.heal_attempts,
                    last_action_at=entry.last_action_at,
                )
            return None

    def record_heal_attempt(self, blocker_id: str, fingerprint: str):
        if self.unrecoverable:
            return
        key = (blocker_id, fingerprint)
        with self._lock():
            if key not in self.entries:
                self.entries[key] = LedgerEntry(blocker_id, fingerprint)
            entry = self.entries[key]
            entry.heal_attempts = min(entry.heal_attempts + 1, 2)
            entry.last_action_at = datetime.utcnow().isoformat() + "Z"

    def escalate(self, blocker_id: str, fingerprint: str):
        if self.unrecoverable:
            return
        key = (blocker_id, fingerprint)
        with self._lock():
            if key not in self.entries:
                self.entries[key] = LedgerEntry(blocker_id, fingerprint, escalated=True)
            else:
                self.entries[key].escalated = True
            self.entries[key].last_action_at = datetime.utcnow().isoformat() + "Z"

    def try_record_heal(self, blocker_id: str, fingerprint: str) -> bool:
        if self.unrecoverable:
            return False
        key = (blocker_id, fingerprint)
        with self._lock():
            if key not in self.entries:
                self.entries[key] = LedgerEntry(blocker_id, fingerprint)
            entry = self.entries[key]
            if entry.heal_attempts >= 2:
                return False
            entry.heal_attempts += 1
            entry.last_action_at = datetime.utcnow().isoformat() + "Z"
            return True


@dataclass(frozen=True)
class SelfHealConfig:
    allowed_jobs: List[str]
    healable_flags: List[str]
    rate_limit_patterns: List[str] = ("429", "rate_limit", "throttled")


class SelfHealResult:
    def __init__(self, action: str, reason: str, attempts: int = 0, escalated: bool = False):
        self.action = action
        self.reason = reason
        self.attempts = attempts
        self.escalated = escalated

    def __repr__(self):
        return f"SelfHealResult(action={self.action}, reason={self.reason}, attempts={self.attempts})"


class SelfHealer:
    def __init__(self, config: SelfHealConfig, ledger_path: Path = Path("blocker_ledger.json")):
        self.config = config
        self.ledger = BlockerLedger(ledger_path)

    def is_rate_limit_flag(self, flag: str) -> bool:
        f = flag.lower()
        return any(p.lower() in f for p in self.config.rate_limit_patterns)

    def attempt_heal(
        self,
        blocked_flag: str,
        blocked_job_id: str,
        caller_job_id: str,
        probe_fn: Callable[[], bool],
        fire_fn: Callable[[str], Any],
        blocker_id: Optional[str] = None,
        state_fingerprint: Optional[str] = None,
    ) -> SelfHealResult:
        if self.ledger.unrecoverable:
            return SelfHealResult("refuse", "unrecoverable ledger state - manual restore required")

        if blocker_id is None:
            blocker_id = blocked_flag.split("_not_", 1)[0]
        if state_fingerprint is None:
            state_fingerprint = blocked_flag

        if blocked_flag not in self.config.healable_flags:
            return SelfHealResult("refuse", f"unlisted flag: {blocked_flag}")

        if self.is_rate_limit_flag(blocked_flag):
            return SelfHealResult("refuse_rate_limit", "429-class flags are never healed")

        if caller_job_id == blocked_job_id:
            logger.info("self-heal-blind guard: %s cannot heal its own flag %s", caller_job_id, blocked_flag)
            return SelfHealResult("refuse_self", "self-guard triggered")

        if blocked_job_id not in self.config.allowed_jobs:
            return SelfHealResult("refuse", f"job {blocked_job_id} not in allowed_jobs")

        entry = self.ledger.get(blocker_id, state_fingerprint)
        attempts = entry.heal_attempts if entry else 0
        escalated = entry.escalated if entry else False

        if attempts >= 2:
            if not escalated:
                self.ledger.escalate(blocker_id, state_fingerprint)
                return SelfHealResult("escalate", "cap (2) reached, escalated once", attempts=attempts, escalated=True)
            return SelfHealResult("no_op", "already escalated, ignoring", attempts=attempts)

        probe_ok = probe_fn()

        if not probe_ok:
            return SelfHealResult("no_op", "probe confirms real block", attempts=attempts)

        if not self.ledger.try_record_heal(blocker_id, state_fingerprint):
            return SelfHealResult("no_op", "concurrent healer already consumed final attempt slot", attempts=2)

        try:
            fire_fn(blocked_job_id)
            return SelfHealResult("heal", "probe-ok → fired once", attempts=attempts + 1)
        except Exception as e:
            logger.exception("fire_fn failed")
            return SelfHealResult("error", f"fire failed: {e}")


def main():
    if len(sys.argv) < 4:
        print("Usage: python self_heal.py BLOCKED_FLAG BLOCKED_JOB CALLER_JOB", file=sys.stderr)
        sys.exit(2)

    flag, blocked_job, caller_job = sys.argv[1:4]
    config = SelfHealConfig(
        allowed_jobs=["phone_main_loop", "sync_gmail", "sync_calendar", "process_inbox"],
        healable_flags=["gmail_connector_not_connected", "calendar_connector_not_connected"],
    )
    healer = SelfHealer(config, Path("blocker_ledger.json"))

    def dummy_probe() -> bool:
        return True

    def dummy_fire(job_id: str):
        print(f"FIRE: {job_id}")

    result = healer.attempt_heal(
        blocked_flag=flag,
        blocked_job_id=blocked_job,
        caller_job_id=caller_job,
        probe_fn=dummy_probe,
        fire_fn=dummy_fire,
        blocker_id=flag.split("_")[0],
        state_fingerprint=f"{flag}:static-cli-test",
    )
    print(result)


if __name__ == "__main__":
    main()