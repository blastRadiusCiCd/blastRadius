# parked-row-closer

Scoped revision. Accepts an explicit allow-list file of job_ids (one per line; blanks and # comments ignored). Closes *only* listed rows that are parked, whose tool is marked production in REGISTRY.json, *and* that have a promoted successor record for the same tool_name (Tier A chain standard). All other listed rows are skipped with an exact SKIP line naming the reason. Unlisted rows are never touched or logged.

Default (no argument): prints `NO ALLOW-LIST: closing nothing` and exits 0. Empty allow-list file closes nothing. Uses *only* `toolshop_backlog.append_job` with precise evidence string containing the allow-list and successor. Fully idempotent on re-run. Preserves `--self-test`. Root resolved exclusively via __file__ ascent.

`battery.py` exercises all 8 required cases against the real production `main.py`.

Replaces unsafe v1.0.0 (would have closed 49 excess rows).
