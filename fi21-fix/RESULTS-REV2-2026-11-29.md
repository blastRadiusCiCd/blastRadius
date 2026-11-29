# RESULTS — FI-21 fix battery vs REV2 draft, 2026-11-29

Battery: `battery_fi21_fix.py` · Draft under test: `FI-21-DIAGNOSIS-REV2-2026-11-29.md` (the battery's embedded `DRAFT_CODE` constant was replaced with the section-C python block extracted from the REV2 file).

**Score: 11 PASS / 0 FAIL / 0 SKIP** (exit 0).

## Retargeting changes
1. `DRAFT_CODE` replaced with the REV2 draft code (largest python block of `FI-21-DIAGNOSIS-REV2-2026-11-29.md`).
2. **`load_module` now installs the mocks AFTER `exec_module`.** The REV2 code block carries its own `import subprocess` / `import time` and defines `ntfy_topic()` itself, all of which overwrote the pre-exec mocks the wave-3 harness installed. The functions resolve those names from module globals at call time, so post-exec assignment is effective and the mock surface is unchanged.

## Case corrections
1. **Case 5 `send_ntfy_rc1` — corrected to the 3-attempt cadence.** The wave-3 draft returned RETRY/NTFY-REJECT after a single non-255 failure; the wave-3 review flagged that as a MAJOR defect against the design's "up to 3 attempts with 8-second sleep" rule. The fixture now supplies three rc=1 responses and expects 3 calls, 2 sleeps, RETRY/NTFY-REJECT.
2. **Case 6 `send_ntfy_no_topic` — expected status FATAL → RETRY.** REV2's NO-TOPIC path returns RETRY/NO-TOPIC so the pending-escalation record is created and persists (the FATAL status bypassed that persistence — wave-3 review MAJOR, REV2 FIX-NOTES). Still expects zero subprocess calls.
3. **Case 8 `list_drive_folder_happy` — fixture data corrected.** The mock returned the fake client's own source text as its stdout, which is not JSON, so the case was unpassable as written against any draft. The mock now returns the JSON array the client would print (same three rows, including the `badrow` row that must be skipped).
4. **Case 11 `banned_cli_removal` — assertion made docstring-aware.** The check previously failed on any occurrence of the banned CLI's name, including the REV2 docstring sentence documenting its removal. The case now blanks module/function docstring lines (via `ast`) and asserts the name appears nowhere in executable code; the second half (the listing path actually invokes `drive-worker-client.py`) is unchanged.

## Genuine REV2 defects found
None. The shlex-joined remote command construction, the uniform 3-attempt + 8s cadence across DOOR-DOWN / NTFY-REJECT / timeout paths, the RETRY/NO-TOPIC persistence path, and the tolerant Drive-list parser (dict wrappers, alternate timestamp keys) all behave as the REV2 FIX-NOTES document.

---

## Addendum — 2026-11-29 (wave 6b): F3 proof gap closed

The checker verified the F3 fix (BLOCKER — shlex quoting of the ntfy remote command) in the REV2 draft text but marked its battery proof UNVERIFIED: none of the 11 cases fed `send_ntfy` a metacharacter-bearing title or body. Case 12 **`send_ntfy_metachar_quoting`** is now added to `battery_fi21_fix.py`:

- Title: `Alert "quoted"; $(reboot) ` + backtick-`id`-backtick. Body: double and single quotes, semicolons, `$(touch /tmp/pwn)`, backtick-`whoami`, and `rm -rf /` — every shell metacharacter class the BLOCKER named.
- The case captures the remote command string handed to the SSH layer and asserts it **round-trips through a POSIX shell lexer (`shlex.split`) to exactly the intended curl argv** — `["curl", "-s", "-m", "20", "-H", "Title: <title>", "-H", "Priority: urgent", "-d", "<body>", "https://ntfy.sh/test-topic"]` — with the payloads intact inside their single argv elements. Any unquoted interpolation would split the payloads into extra tokens and fail the equality (verified by negative control: the naive unquoted construction splits into 26 tokens, not 10). The call still returns DELIVERED on the mocked `event:message` response, in exactly one subprocess call.

**New score: 12 PASS / 0 FAIL / 0 SKIP** (exit 0) — cases 1–11 unchanged, case 12 PASS. F3 is now battery-proven, not merely text-verified. No genuine REV2 defect exposed.
