# repscan-imp-011

This tool replaces the repeated manual passes for subject=imp-011 (fingerprint 848e06753eb81b9e).

## Replaced Passes
- refill-20261129-222635-IMP-011
- refill2-20261129-222852-IMP-011
- tune-20261129-215526-IMP-011

Total spend to date on the replaced shape: $0.0298.

The tool reads `input.txt`, performs a deterministic scan, and emits `output.md` and `scan.json`. All core logic is stdlib-only. The tool tree follows the born-terminable standard and includes a battery test that exercises real behaviour.

**Status**: production-ready, deterministic, terminable.
