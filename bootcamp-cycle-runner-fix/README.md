# Bootcamp Cycle Runner Fix

Redirects cycle TMPDIR to a guaranteed disk-backed location. Makes all root resolution lazy so that runner_fix, bt_guard, rebuild, teardown, battery and main import cleanly in an isolated harness copy that has no toolshop ancestor. When no root is found CYCLE_TMP_BASE falls back to a tree-local .cycle-tmp directory and guarded_cycle returns a class-s engine-load-failure report instead of raising. Failures carry the real subprocess stderr and exit code. When a root is present behavior is identical to the predecessor (bootcamp/.cycle-tmp, named timeout reports, success-path JSON write).

The battery implements exactly the 9 must-cases (the original 7 plus two entry-point invocation cases that are sensitive to the manifest entry) listed in the governing packet and exits 0 only when all pass. The new cases run the real main.py (both in the shipped tree and in an isolated full copy) exactly as the harness invoke specifies. main.py performs a smoke demonstration of the crash-reporting path.

This satisfies the boot-camp harness gate: real battery green, semantic mutant makes battery fail as required, cosmetic mutant keeps battery green.
