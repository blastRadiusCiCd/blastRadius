# logan-meter

Per-item usage meter for the second executor's GitHub Copilot work.
Built for graph task LOGAN-BURST-T1: the owner rule is that no work
shifts to that seat before a meter exists. This tool is the meter;
it routes no work.

There is no API meter source for the seat phone-side, so rows are
manual/log-fed: whoever observes usage (a session log extract, a
credits screen) appends one row per item.

## Invoke

    python3 logan_meter.py append --item <ID> --units <N> [--session <repo/session>] [--note <text>] [--ts <ISO>]
    python3 logan_meter.py report [--pool <N>] [--format text|json]
    python3 logan_meter.py setpool --credits <N>
    python3 logan_meter.py --ledger <PATH> <command> ...   # alternate ledger

## Behavior

- Ledger: `usage-ledger.jsonl` beside the tool, one JSON object per
  row: item, ts, units, session, note. Append-only.
- Units are credits when the source provides credits, tokens when it
  provides tokens; units must be positive — zero/negative appends are
  refused and leave the ledger untouched.
- Report: per-item table (entries, units, last ts), a RUNNING total,
  and — when a pool figure is supplied (`--pool` or `setpool`) —
  remaining credits and a `*** CREDITS EXHAUSTED ***` marker once the
  running total reaches the pool.
- Credits reset for the seat: 2026-11-30 18:00 America/Chicago
  (register figure). After that instant the report flags the pool
  figure as possibly stale.

## Battery

    python3 battery.py    # fixture appends, totals, report render, negative-unit refusal
