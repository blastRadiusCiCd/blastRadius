# repscan-courier-inbox-diff

This tool replaces the repeated `courier-inbox-diff` phoenix-activity pattern (fingerprint `f2aca75d43713a48`) that appeared 1001 times in paid agent ticks.

It provides a deterministic, stdlib-only implementation that ingests previous and current courier inbox snapshots and emits `diff.json` (structured added/changed/removed data) and `summary.txt`.

The tool tree follows the born-terminable standard and includes a battery test exercising realistic inbox change scenarios.

See `manifest.json` for the formal contract.
