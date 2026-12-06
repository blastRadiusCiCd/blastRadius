# dependency-guard

Flags malformed dependency entries in the worklist sheet ("What is
waiting on Robb"), built on Robb's direct order 2026-12-05 after the
dependency root-cause check
(`~/workspace/agent-system-notes/DEP-AUDIT-ROOTCAUSE-2026-12-05.md`)
found the failure class: the sheet has no Dependencies column —
dependencies are free prose in Waiting-on (F) / Next-trigger (G) /
Description (E), with no validation. That produced neighbour-slip
pointers (W20->W34, W7->W11, W6->W18), a stale W73 (completion
updates never touch F/G), and a blank W74 Waiting-on.

## What it flags

- **bad-pointer** — a W/P row ID referenced in F or G that is not a
  row in the sheet. Self-references and ranges (W16-W18) resolve
  against the live ID set.
- **blank-waiting** — Waiting-on (F) literally empty on an active row
  (Status not Done / Parked / On hold). `-` is the sheet's accepted
  "nothing" marker and is never flagged — rows carrying it under a
  leave-as-is ruling (P17, W36) pass.
- **stale-pending** — F or G still claims pending work while the row
  records it finished: Status = Done with a non-`-` Waiting-on, or
  the Description says live-proven / verified while F/G carries
  pending language.

Flags only. The guard **never writes the sheet** — fixing a flagged
entry stays a deliberate act through Relay's sheets-write pen drop.

## Invocation

From Relay's cycle (home node), once per cycle:

```
python3 ~/workspace/toolshop/dependency-guard/dependency_guard.py --live
```

Offline / test (grid JSON export, `{"Work": [[...]], "Phone": [[...]]}`):

```
python3 ~/workspace/toolshop/dependency-guard/dependency_guard.py --grid grid.json
```

Exit codes: 0 no flags, 3 flags found, 2 auth missing/unusable,
1 any other failure. One Shape A line per flag plus a run summary,
to stdout and `state/flags.log` (`--log PATH`, `--log -` for stdout
only, `DEP_GUARD_LOG` to override).

## Auth

Read-only. The Google service-account key Relay already uses on the
home node: `~/relay/service-account.json` (override with `--key` or
`DEP_GUARD_KEY`), JWT bearer exchange signed with openssl, stdlib
HTTP only, `spreadsheets.readonly` scope. The key is read, never
copied, never logged.

## Battery

`battery.py` — CASE protocol, fixture grids only: clean grid,
bad pointers in F and in G, self-reference, blank Waiting-on on an
active row, the accepted `-` form (P17/W36 shape), blank on a Done
row, both stale-pending patterns, and the corrected live-proven
form. The live sheet is never touched by the battery.

## Wiring

Wired into Relay's cycle (`~/relay/relay.py` on the home node) via
`relay_dep_guard.py` in this tree: place it at
`~/relay/relay_dep_guard.py` and call `dep_guard_run(dry_run=...)`
in the cycle immediately after `sheets_write_drop_run()` — same
pattern as the SheetsWriteIntake pass. The run function invokes this
tool with `--live`, mirrors its Shape A lines into the cycle log,
and never raises: a guard failure cannot break the cycle.
