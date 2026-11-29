# Fingerprint gate

`fingerprint_scan.py` is the no-fingerprint compliance gate: a HARD hit
blocks a work-bound artifact. Run it on every outbound artifact before
dispatch.

    python3 fingerprint_scan.py [--propose] [--proposals PATH] [--precedent PATH] <file>...

Exit 0 = no HARD hits. Exit 1 = HARD hits (printed with line numbers).
EXCEPTED hits (scoped exceptions) and OUT-OF-SCOPE hits (rules below)
are always printed, never silently passed.

## Rules added by the scanner-completion tranche (2026-11-28)

Governing precedent note (human record):
`~/workspace/agent-system-notes/fleet/registry/fingerprint-precedent.md`
Machine-readable companion (the scanner reads this):
`~/workspace/agent-system-notes/fleet/registry/fingerprint-precedent.json`
Default location is resolved relative to the scanner; override with
`--precedent PATH` or the `FINGERPRINT_PRECEDENT` convention of passing
the path explicitly in battery runs.

- **Charter exceptions** — per charter file, pattern class seat
  vocabulary only, scope = the WARP FLAG clause's required wording
  only. The scanner narrows the file+class EXCEPTIONS entry with a
  clause-scope predicate (the hit's line must be inside the WARP FLAG
  clause paragraph). PROPOSAL FLAG lines are not covered; a gated word
  elsewhere in a charter still blocks.
- **Citation-span skip** — in `proposals/friction-flags.jsonl`, a hit
  is skipped only inside a citation span (`quote`, `citations[].quote`,
  `friction` when identical to the row's `quote`, or the cited source's
  filename in `source`/`source_path`) whose text is an exact substring
  of the cited own-side source file. This is a skip RULE, not an
  exception. Authored gated text in a citation field that is not a
  substring of the cited source still hits HARD (anti-laundering).
- **Generated-record scope rule** — out of scope by RULE only when all
  three hold: (i) path under a generated-record prefix named in the
  precedent note (initial: `fleet/queues/`); (ii) the file matches a
  record class registered in the companion JSON (schema/generator id,
  required keys verified on every record); (iii) the hit span is
  emitter-written or recorded third-party output — spans under a
  class's registered authoring keys stay in scope. There is NO
  path-class exception for `fleet/queues/` (rejected). Emitter source
  code stays in scope. A file failing any test stays in scope and
  surfaces as a proposals row. Never sanitize a log, reservation, or
  result file to satisfy this gate.
- **Structured proposals** — on EVERY scan with HARD hits the scanner
  writes a proposals JSONL beside its results (default
  `./fingerprint-proposals.jsonl`). One row per (token, pattern class,
  basis, suggested disposition, published source); disposition is a
  function of basis (see the precedent note). `--propose` forces the
  file on a clean scan; it is not the only way rows exist.
- **Emitter predicates** — the three emitter grants (schemas field
  list, dispatcher key emission, pacer sidecar emission) are recorded
  in the precedent note as structural predicates, not greps. The
  scanner validates the corresponding EXCEPTIONS entries against the
  predicates on every run; a mismatch prints PREDICATE-MISMATCH and
  withholds the exception for that run. A later file matching a
  granted predicate is registered mechanically and reported as a
  delta; a file failing the predicate needs a proposals-row confirm.

## Battery

    python3 battery/run_battery.py

Writes `battery/RESULTS.txt`. Fixtures under `battery/fixtures/` are
scan targets only; they intentionally contain gated strings.
