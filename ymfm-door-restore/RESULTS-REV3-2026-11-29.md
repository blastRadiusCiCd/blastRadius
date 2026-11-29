# RESULTS — DOOR-RESTORE battery vs REV3 draft, 2026-11-29

Battery: `battery_door_restore.py` · Draft under test: `DRAFT-REV3-2026-11-29.md` (largest python block extracted by the battery itself).

**Score: 12 PASS / 0 FAIL / 0 SKIP** (exit 0). Case count rose 10 → 12 (two cases added for the REV3 fixes; the six original classification fixtures are unchanged).

## Retargeting changes
- `MD_PATH` changed from `DRAFT-REV2-2026-11-29.md` to `DRAFT-REV3-2026-11-29.md`.
- `ProbeMocker.run_through_door` heartbeat branch generalized for the REV3 fixture-format extension: the age query now parses the path out of the `test -f <path>` command and answers from the fixture's per-path `heartbeat_ages` map when present, falling back to the single `heartbeat_age` value. No existing case's expectation changed.

## Cases added
1. **`classify-config-override` (REV3 battery plan, fixture 7) — PASS.** The module's real `is_heartbeat_fresh()` runs with `module.CONFIG` taken from the fixture (`heartbeat_path=/tmp/door-restore-test/hb-override`, `heartbeat_max_age_s=10`); the mocked door reports age 30 at the override path and age 5 at the default path. Classification is SERVICES-DOWN: 30 > 10 under the configured threshold, even though age 30 would be fresh under the 45s default and the default path is fresh. This proves the classifier follows the configured path and threshold, not the defaults — the behavior the REV2 checker FAIL (F3) required.
2. **`import-no-side-effects` — PASS.** The extracted REV3 module is imported in a subprocess with `HOME` pointed at a fresh temp dir; the import exits 0 and no `fleet/` tree is created under the temp HOME. This empirically proves the REV3 fix for the import-time defect (REV2 executed `LOG_PATH.parent.mkdir(...)` at import). Corroborated in-process: this battery run's own import of the REV3 module did not recreate `~/fleet` in the real home directory.

## Run output
```
PASS classify-tailnet-down
PASS classify-wsl-down
PASS classify-services-down
PASS classify-ollama-app-down
PASS classify-stale-heartbeat
PASS classify-healthy
PASS classify-config-override
PASS import-no-side-effects
PASS human-step-emitted-only-for-wsl
PASS verify-true-only-for-healthy
PASS main-healthy-exits-zero-no-act
PASS main-services-down-performs-restart-and-exits-zero
BATTERY DOOR-RESTORE: 12/12 PASS
```

## Genuine REV3 defects found
None.
