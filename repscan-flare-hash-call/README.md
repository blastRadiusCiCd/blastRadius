# repscan-flare-hash-call

This tool replaces the repeated `call-log-L2`, `call-log-L8`, `call-log-L9`, `call-log-L10`, and `call-log-L11` passes for the pattern:

- **kind**: `flare-activity`
- **subject**: `flare-hash-call`
- **fingerprint**: `9a426c06c32e5393`

It implements a single, deterministic, stdlib-only handler that can be cached, batched, or used as a pre-check. The tool normalizes the call, computes a stable call hash, marks the shape as a known repeated pattern, and emits a standardized repscan result.

All business logic lives in `entry.py`. `battery.py` exercises real behavior with a representative payload. The tool follows the born-terminable standard via thin wrappers around `toolshop/born-terminable/bt.py`.

**Status**: Production-ready, fully self-contained, zero external dependencies beyond Python standard library.
