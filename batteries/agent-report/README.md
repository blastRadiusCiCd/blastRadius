# agent-report — consolidated per-agent report (Imperatives Row 4)

Closes the Row 4 gap: the components existed (meter logs, spend
ledger, roster) but no single consolidated report did. This tool
emits one report listing every Sheet2 roster seat exactly once,
with name, threads running, capacity, used, used %, available %
plus all 28 roster fields, each figure citing its source.

## Invoke

```
python3 ~/workspace/toolshop/agent-report/agent_report.py
python3 ~/workspace/toolshop/agent-report/battery.py
```

Options: `--out-dir DIR` (default below), `--max-source-age-hours H`
(default 168; a stale or missing source exits 2 and writes nothing —
stale/partial reports fail loud, per Row 4 acceptance).

Cadence (Row 4: at least every 30 min and on state change) is an
invoke contract for a scheduler; this tool registers no schedule
itself.

## Inputs (read-only, phone-side)

- `toolshop/imperatives-sync/registers-state.json` — Sheet2 roster (12 seats, 28 cols)
- `toolshop/imperatives-sync/state.json` row 4 — acceptance criteria / definition of done
- `agent-system-notes/rex-meter-log.md` — Rex spend readings (latest = used/spend)
- `agent-system-notes/grok-seat/spend-ledger.tsv` — Grok per-call costs (summed; unparseable cost cells fail loud)

Rex/Grok parsing follows the same rules as the existing
`agent-system-notes/runway.py` / `spend_join.py` — reused, not rebuilt.

## Outputs

- `agent-system-notes/imperatives/AGENT-REPORT.md`
- `agent-system-notes/imperatives/AGENT-REPORT.json`

Unobserved values are carried as explicit markers (UNMETERED,
UNOBSERVED, UNKNOWN, UNCAPPED); percentages are computed only when
used and capacity are both numeric with capacity > 0.
