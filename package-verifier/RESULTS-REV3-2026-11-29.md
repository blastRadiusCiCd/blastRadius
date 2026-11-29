# RESULTS — package verifier battery vs REV3 draft, 2026-11-29 (wave 5a)

Battery: `battery_verify_package.py` · Draft under test: `PKG-VERIFIER-DRAFT-REV3-2026-11-29.md` (largest python block extracted by the battery itself).

**Score: 7 PASS / 1 FAIL / 0 SKIP** (exit 1). The defect that failed against REV2 (`whole-good`) now passes; the one remaining failure is a stale battery expectation superseded by the ratified ruling — see "Remaining failure" below.

## Retargeting change
- Draft path changed from `PKG-VERIFIER-DRAFT-REV2-2026-11-29.md` to `PKG-VERIFIER-DRAFT-REV3-2026-11-29.md`.

## Case correction (one, per the ruling)
1. **Case 1 `whole-good` — corrected to the ruling's canonical construction.** The wave-5a design ruling (pass 1) holds that WHOLE-FILE hashes live outside the hashed file: the old fixture embedded a `STATED-HASH` in the header and zero-canonicalized it before hashing — the unsatisfiable construction recorded in RESULTS-REV2. The corrected fixture declares `HASH-SCOPE: WHOLE-FILE` with **no** `STATED-HASH` line, computes the SHA-256 over the final file bytes, places it in `fixture-whole-good.json` as `{"sha256": ...}`, and invokes the verifier with `--sidecar`. Result: **PASS whole-good** (VERIFIED, exit 0).
2. No other case was edited.

## Run output
```
PASS whole-good
PASS body-good
PASS sidecar-good
FAIL 085-reproduction: 4 (missing expected diagnostic)
PASS undeclared (UNDECLARED-SCOPE exit 3)
PASS malformed-missing-fields
PASS mismatch-no-diagnostic
PASS nonexistent-path
BATTERY PKG-VERIFIER: 7/8 PASS
```

## Remaining failure — expectation superseded by the ruling, not a code defect
- **Case 4 `085-reproduction`** still expects `MISMATCH` (exit 2) + the `PROBABLE-CAUSE: Hash scope confusion` diagnostic, per the pre-ruling spec. REV3 implements the ruling: `HASH-SCOPE: WHOLE-FILE` together with an embedded `STATED-HASH` is rejected as **MALFORMED (exit 4) before any hash computation**, so no diagnostic is produced — the verifier returned exactly exit 4. REV3's own `fixtures/spec.txt` item 4 was rewritten to prescribe this outcome and states that the ruling supersedes the former expectation for this shape, keeping the fixture as the ruling's regression case.
- The case was left unedited under the wave-5a instruction to correct `whole-good` only. Named follow-up: update battery case 4 to expect MALFORMED / exit 4 for the 085 shape, after which the battery should read 8/8 against REV3.

## Follow-up run — case 4 correction applied (2026-11-29)

- **Case 4 `085-reproduction` — corrected.** The case now expects `VERDICT: MALFORMED` with exit 4 for the 085 shape (`HASH-SCOPE: WHOLE-FILE` + embedded `STATED-HASH`), per REV3 spec item 4 and the ratified ruling: WHOLE-FILE hashes live only in sidecars, and the WHOLE-FILE + embedded-STATED-HASH shape is rejected as MALFORMED before any hash computation. The fixture itself is unchanged and remains the ruling's regression case; only the expectation (and the battery header note) changed. No other case was edited.

## Run output (after correction)
```
PASS whole-good
PASS body-good
PASS sidecar-good
PASS 085-reproduction
PASS undeclared (UNDECLARED-SCOPE exit 3)
PASS malformed-missing-fields
PASS mismatch-no-diagnostic
PASS nonexistent-path
BATTERY PKG-VERIFIER: 8/8 PASS
```

**Final score vs REV3: 8 PASS / 0 FAIL / 0 SKIP** (exit 0).
