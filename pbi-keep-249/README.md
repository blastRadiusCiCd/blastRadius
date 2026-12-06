# pbi-keep-249

This tool is the deterministic, born-terminable replacement for the repeated manual house-style lint passes (top navigation, right-hand slicers, approved color tokens only).

It implements the complete specification in JEWEL-SPEC-249.md: inventory of inputs, navigation check, slicer zone check, color token validation against the rule set, structured lint report, and Shape A logging. Exit code is non-zero exactly when violations are present.

The tool tree satisfies the bt-standard (sha256:c8a6cc92567f). All artifacts are declared in `presence.json`. `teardown.py` and `rebuild.py` are thin wrappers over the single engine. `battery.py` exercises real behaviour, follows the promotion pipeline battery protocol, and produces identical outcome vectors before and after teardown/rebuild.

**manifest.json** defines the promotion contract. The entry point is `lint.py` (stdlib only). The tool writes a declared runtime log and a caller-specified lint report.

See `presence.json` for the full inventory of owned and observed artifacts.
