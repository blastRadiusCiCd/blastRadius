# repscan-pen-drain-manifest-append

This tool replaces the repeated manual `pen-drain-manifest-append` pattern (fingerprint 597b40191cff64a6) observed in 304 Phoenix activity log entries.

It performs a deterministic, idempotent append of entries drained from the repetition scanner pen into the target manifest (JSONL, keyed by `id`).

Previously performed by hand inside paid agent ticks (`pen-drain@...`, `keep-working@...`, `lex-loop@...`). This tool eliminates that labor.
