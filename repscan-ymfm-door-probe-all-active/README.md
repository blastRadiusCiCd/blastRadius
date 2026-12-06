# repscan-ymfm-door-probe-all-active

This tool deterministically replaces the repeated `kind=ymfm-activity subject=ymfm-door-probe-all-active fingerprint=9a1da2217464ab20` pattern.

**Occurrences replaced**: 152  
**Observed in passes**: door-watch-L2, door-watch-L5, door-watch-L9, door-watch-L10, door-watch-L11

Instead of routing each occurrence through an LLM pass for probe/check/fault-handling logic, this tool provides a fixed, production-grade resolution that marks the repetition pattern as closed.

Part of the repetition-scanner/ymfm-activity family. Promoted to phone destination.
