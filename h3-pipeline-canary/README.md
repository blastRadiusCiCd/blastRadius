# h3-pipeline-canary

This tool replaces the repeated manual tsb-manual-20261205220407 passes for subject=h3-pipeline-canary.

It is the observable payload for the CANARY BUILD — H3 end-to-end unaided-flow proof (Robb order 2026-12-05 21:58 CST). Its sole purpose is to prove that a fresh job can flow intake -> consumer -> feeder -> consumer -> boot camp -> promotion on the trigger chain alone, with no manual stage runs and no timed-pass dependence.

The entry script (`canary.py`) prints exactly one line (`CANARY-OK h3-pipeline-canary`) and exits 0. It is stdlib-only, takes no inputs, writes no files, and has no side effects. `battery.py` exercises the real behaviour (exact output line + exit code).

This tool may be demoted after the proof is complete.
