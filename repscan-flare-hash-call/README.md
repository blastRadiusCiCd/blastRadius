# repscan-flare-hash-call

The tool normalizes repscan flare hash calls by computing and attaching deterministic kind, subject, and fingerprint metadata.

It replaces the repeated pass that left kind=None subject=None fingerprint=None.

The entry script (main.py) accepts a call context argument, computes a stable fingerprint using SHA-256, assembles the normalized record, prints it to stdout, and records it to the workspace. It is stdlib-only. `battery.py` exercises the real behaviour.
