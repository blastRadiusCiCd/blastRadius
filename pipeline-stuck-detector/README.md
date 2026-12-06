# pipeline-stuck-detector

This tool implements the complete deterministic pipeline stuck detector specified in `agent-system-notes/pipeline/STUCK-DETECTOR-SPEC-2026-12-04.md`.

It replaces the repeated `tsb-manual-20261204001205` manual backlog job pattern (and all prior session-bound watching) with a born-terminable, config-driven component owned by ACT:00000004.

**Key contracts satisfied:**
- Scans only config-listed sources; new pipelines require no code change.
- S1-S4 classification with dwell thresholds from `config/thresholds.json`.
- Append-only `state/stuck-records.jsonl` (never duplicates item+stage).
- Emits BRK- manifests to `maintenance-actor/inbox/`; reuses existing classifier, root-cause index, GRANTS.json, and Maintenance Actor loop unchanged.
- Routes delegation-covered (S3) items exclusively to the maintenance actor.
- keep-working-sweep contract, Auditor-style callable entrypoint, census line, fail-closed behavior.
- Battery exercises all required fixture cases including dedupe, clear-on-evidence, and unreadable-source failure.

The tool tree is born-terminable (presence.json + thin bt.py wrappers). Promotion integrates it into the 5-minute keep-working cadence after battery and cycle test pass.

No model in the loop. No repairs performed by this tool. Detection and repair remain separate components.
