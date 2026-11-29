# Imperatives Panel

Data generator for the second ymfm dashboard window — the authority view:
Imperatives workbook state and metrics, with an estimated ETA shown as
"ETA" on anything outstanding where an ETA basis exists.

## Invoke

```
python3 ~/workspace/toolshop/imperatives-panel/imperatives_panel.py
python3 ~/workspace/toolshop/imperatives-panel/battery.py
```

The generator writes `~/workspace/agent-system-notes/imperatives/imperatives.json`
and pushes it through the ymfm SSH door to
`/mnt/c/Users/cesco/bus/imperatives.json` (base64 over
`agent-system-notes/fleet/ymfm/ymfm-ssh.sh`), verified by read-back
sha256. The battery re-derives every figure independently and re-checks
the push hash.

## Sources

- Sheet1 %s: `toolshop/imperatives-sync/state.json` (column J, live at
  each run); pre-acceleration %s are the recorded 2026-11-28 baselines in
  `ACCELERATION-WORKLOG.md`.
- Sheet2 roster / Sheet3 register: `toolshop/imperatives-sync/registers-state.json`.
- Seat states: `agent-system-notes/imperatives/ASSIGNMENT-BOARD.json`;
  Rex budget %: `AGENT-REPORT.json`; Grok spend: summed live from
  `agent-system-notes/grok-seat/spend-ledger.tsv` (never hardcoded).
- Pen state: live INPUT/OUTPUT listings via the drive-worker client.
- Outstanding display (2026-11-28 19:14): rows are GROUPED by owner
  generator-side — each group opens with a count header in the same
  row shape ("46 queued — top 5 shown", or "N queued" when all fit),
  shows only the owner's oldest 5 queued items (start ascending,
  undated last), and groups are ordered by queue depth descending.
  The row schema is unchanged; the watch renders the list flat.
- Outstanding, every seat's queue (panel-gap fix, 2026-11-28): besides
  the pen filings, OUTSTANDING is built from —
  - the work graph (`agent-system-notes/backlog/work-graph.jsonl`):
    tasks with status ready / in-flight / claimed, owner = the task's
    executor (phoenix and authoring → Phoenix; cli → Rex, whose CLI
    slots execute work-side; an unmapped executor keeps its raw label,
    capitalized, e.g. Checker). The graph's inline statuses lag
    reality, so a task is also excluded when the pool log
    (`agent-system-notes/pool-queue-log.md`) carries its completion
    record — the task id in subject position (line start, after the
    optional `- <date> <time> CST:` prefix) followed by `| DONE |` or
    ` DONE`. Run summaries that merely enumerate ids are not evidence.
  - the courier log (`courier/courier.log`): a packet with a
    dispatch-status line (SENT / DISPATCHED / QUEUED / PENDING) and no
    terminal line (OK / ERROR / DRYRUN / FAIL) under the same packet
    name is in flight; owner is the seat in its `FOR-<SEAT>__` prefix.
    courier.py currently logs only terminal lines, so this source
    yields zero rows — a true zero, verified by the battery, not a
    blind spot.
  - the ymfm bus: a door probe counts package folders in the bus
    `inbox` + `doing`; when non-zero, one row owned by OBSIDIAN (the
    agents-panel display name for the node) carries the count, started
    at the oldest package's mtime. A failed probe emits no row rather
    than a fabricated count. The count is live — the claim loop drains
    the FEED queues between runs.
  Row order: pen filings, then graph rows, courier rows, the bus row,
  then the fixed rows (ARCH-000114 gate, blocked seats, NTFY). A seat
  with no queue contributes no rows because it has none — never
  because the panel does not look.

## ETA basis and honesty rules

- `eta_basis` is carried once in the JSON: **"at 24h pace"**.
- Per imperative: ETA = remaining points / points gained in the last
  24h (current % minus the pre-acceleration %), rounded up, rendered
  `~Nd`. If the 24h gain is zero or negative, or the row is at 100%,
  ETA is `null` (renders —). No other pace is ever substituted.
- A pen filing is outstanding when its package sits in pen INPUT with
  no substantive return in pen OUTPUT — for an ARCH package, an
  `ARCH-nnnnnn-RESULT*` or `ARCH-nnnnnn-RETURN-BUNDLE*` item.
  CLASSIFIED sidecars and DEFECT notices are intake records, not
  returns. Outstanding pen items carry ETA `null`: a work-side return
  has no measured pace phone-side, so any date would be fabricated.
- Gated items (ARCH-000114 behind the ARCH-000113 RESULT), the blocked
  seat (Logan meter — enabling build owned by Phoenix),
  and the owner-side NTFY check all carry ETA `null` with the gate,
  blocker, or owed check named in the note. An ETA appears only where
  a measured pace exists. The REMOVED seat generates no outstanding
  item at all.
- Scope-locked Sheet1 rows (2 Full design, 6 Mining register,
  7 Mining continuous, 9 Verifiable authority) carry ETA `null` plus
  an `eta_note`: their % changes on 2026-11-28 were re-scopes, not
  pace, so the 24h-pace formula has no basis for them. Row 2 is a
  rollup — not a completable — so its ETA is null permanently
  (`eta_note`: "rollup — not a completable"); rows 6/7/9 read
  "scope-locked 2026-11-28 — ETA rebases after 24h of new pace".
  Rows 4, 5, 8 keep pace ETAs and `eta_note` null.
- Row 3 (Warp on ymfm) is **measured, not stored** (Grok G1 design,
  2026-11-28): its % is demanded heavy-slot utilization over the
  trailing 15 minutes, reconstructed from the node bus `events.log`
  by a door probe + `compute_utilization()`. Demanded seconds =
  seconds when the heavy queue was non-empty or a heavy job was
  running; run seconds = seconds the heavy lock was held (a heavy
  job's run interval is claim → its terminal done/finished/set-aside
  event). Heavy = the one-heavy-model class — payload model
  `qwen2.5:7b-*` (SAGE) when a package declares one, else the SUM7B
  name suffix; SUM/TRIAGE (llama3.2) and EMBED (nomic) are light.
  ETA is `null`; the `eta_note` carries the split beside the number —
  "utilization, trailing 15m — gated hot Ns · gated blind Ms" (plus
  "· other wait Ns" when non-temperature refusals or ungated
  queueing consumed demanded seconds): gated hot = demanded seconds
  deferred on a temperature reading (the heat gate), gated blind =
  demanded seconds deferred with no usable sensor (vitals stale /
  file missing). A stall therefore cannot hide inside the number.
  Empty demanded (heavy queue empty all window) → `pct` is `null`
  and the note reads "N/A — heavy queue empty in window". Two
  honest limits are flagged in the note when they occur: a heavy
  package's demand is visible only from its first pickup (arrival
  itself is not an event), and a heavy package sitting in the inbox
  with no event coverage for the window appends "· queue beyond
  event coverage not counted". If the door probe fails, `pct` falls
  back to the stored Sheet1 value and the note reads "node probe
  failed — stored value shown". The stored J value for row 3 is
  otherwise ignored.

## Start / pending

- Every imperatives row carries `start` from Sheet1 column H,
  normalized to ISO (a datetime gains the CST offset; a date-only
  value stays date-only). Null only if H is empty/unparseable.
- Every outstanding row carries `start`: pen filings use the Drive
  file's **ModTime** from the worker-client listing — the listing
  carries no created-time field, so ModTime is the filing time;
  the ARCH-000114 gate item uses ARCH-000113's filing time (its
  INPUT ModTime); the Logan block uses 2026-11-27 (the unmetered
  ruling date); the NTFY item uses 2026-11-28. Work-graph rows use
  the task's `ready_since` (or claim/queue timestamp) when the record
  carries one — most open tasks carry none, so their start is null
  and PEND renders "—" while the note names the graph status; courier
  rows use the dispatch line's timestamp; the bus row uses the oldest
  queued package's folder mtime. All outstanding rows carry ETA
  `null`: no measured pace exists for any of these queues.
- The watch renders START as `MM-dd HH:mm` (`MM-dd` for date-only)
  and computes PEND at render time from start vs now — `1d 3h` at
  24h+, total hours (`3h`) under that, `45m` under an hour — so the
  pending age stays live between generator runs. A null start
  renders "—" in both columns.
