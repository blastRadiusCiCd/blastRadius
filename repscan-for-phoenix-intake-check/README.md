# repscan-for-phoenix-intake-check

This tool replaces the repeated manual `phoenix-activity` operations (subject=`for-phoenix-intake-check`, fingerprint=`f65f0bdd133db035`) that occurred 961 times inside paid agent ticks.

**Backlog job**: tsb-5ae49855  
**Source**: repetition-scanner/phoenix-activity  
**Replaces**: lex-loop passes such as lex-loop@20261125-1841-L201 through lex-loop@20261125-1906-L206 and all subsequent identical work.

The deterministic tool scans an activity log, counts matching repetitions, applies a clear decision threshold, and emits both a machine-readable result and a human-readable report. It is born-terminable and exercises its real behaviour via `battery.py`.

See `manifest.json` for the formal interface.
