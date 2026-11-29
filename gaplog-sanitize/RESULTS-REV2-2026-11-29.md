# RESULTS — GAP-LOG sanitize battery vs REV2 draft, 2026-11-29

Battery: `battery_sanitize_prose.py` · Draft under test: `GAPLOG-SANITIZE-DRAFT-REV2-2026-11-29.md` (largest python block extracted by the battery itself; the battery's embedded fallback copy is not used).

**Score: 7 PASS / 0 FAIL / 0 SKIP** (exit 0).

## Retargeting change
- Draft path changed from `GAPLOG-SANITIZE-DRAFT-2026-11-29.md` to `GAPLOG-SANITIZE-DRAFT-REV2-2026-11-29.md`.

## Case corrections
1. **Case 3 `hard_hit_in_non_prose_file` — expectation inverted (was: success + `verified_clean` True; now: RuntimeError, build fails).** Reason: the wave-3 draft's post-scan only re-checked prose files, so a surviving HARD hit in a non-prose file still produced `verified_clean=True` — the wave-3 review's MAJOR finding ("post-scan verified_clean ignores non-prose HARD hits"). REV2's post-scan counts ANY remaining HARD hit and raises RuntimeError, matching the docstring contract ("any remaining HARD hit fails the build"). The case still asserts the non-prose file is never modified and the clean prose file is untouched.
2. **Case 2 `hard_hit_no_table_entry` — structure fixed (no expectation change).** As written in wave 3, the `except RuntimeError` handler sat outside the `TemporaryDirectory` block, so its file-integrity check read an already-deleted temp dir and crashed the whole battery with FileNotFoundError before cases 3–7 could run — against any draft version. The catch now happens inside the with block; the expectations (RuntimeError raised, bundle file not partially edited) are unchanged.

## Genuine REV2 defects found
None. The REV2 fixes all verify: the placeholder-SHA table entries are gone (default table is empty; a real hit with a proper table entry sanitizes — case 1), multiple hits are collected against original content before applying (no lookup corruption), and the post-scan gate now covers non-prose HARD hits (case 3).

---

## Addendum — 2026-11-29 (wave 6b): F2 proof gap closed

The checker verified the F2 fix (multiple hits on one line) in the REV2 draft text but marked its battery proof UNVERIFIED: the results above asserted the behavior in prose and named no case. Case 8 **`multiple_hits_same_line`** is now added to `battery_sanitize_prose.py`:

- A span-reporting scanner emits one hit record per marker occurrence, so line 2 of the fixture GAP-LOG.md — carrying two HARD spans (`Alpha HARDMARKER and beta HARDMARKER both on one line.`) — produces **two hit records for the same line**, each with a table entry keyed to the original line's SHA.
- The case asserts: `verified_clean` is True (the post-scan re-scan reports no remaining HARD hit), `applied_to == ["GAP-LOG.md"]`, `lines_changed == [2]` (the line is replaced exactly once despite two hit records), `original_line_hashes["2"]` equals the SHA of the **original** line, no `HARDMARKER` survives in the transformed file, and the replacement text is present.
- This is the exact shape the wave-3 draft mishandled: it re-read the file per hit and keyed the lookup on the already-replaced line, so the second hit record missed the table and raised RuntimeError. REV2 collects all changes against the original content before applying any of them.

**New score: 8 PASS / 0 FAIL / 0 SKIP** (exit 0) — cases 1–7 unchanged, case 8 PASS. F2 is now battery-proven, not merely text-verified. No genuine REV2 defect exposed.
