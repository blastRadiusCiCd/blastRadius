# relay-charter-intake

This tool implements the charter intake kind for Relay filings. It closes the charter-filing hole identified 2026-12-04: a staged charter could sit for ~55 minutes with no corresponding backlog job because no automated intake existed.

**Replaces**: manual hand-filing of charters (the coverage-checker orphan case).

The executor parses the charter header, builds a record for the backlog, invokes enqueue, and writes a confirmation record so every filing has a visible completion check (class-5 rule). Triggered solely by files_changed substrate on the charters staging folder; no cron.

See the governing charter (toolshop/toolshop-backlog/state/charters/tsb-manual-20261204161019.md) for the exact contract, build standard, close condition, and output format.

The tool tree satisfies the born-terminable standard (presence.json, thin teardown/rebuild wrappers, cycle-tested). All gates (manifest, fingerprint, born-terminable, battery) pass.
