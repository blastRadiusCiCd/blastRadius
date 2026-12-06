# forge-detection-routing-amendment

This tool tree replaces the repeated manual pass shape (tsb-manual-20261204003117 and its amendment tsb-manual-20261204003257) with a deterministic, born-terminable tool.

## Root Cause Analysis (charter deliverable)

The existing guardian-cycle health check / daemon-health discovery tool **did not** catch the ~4.2-day FORGE stall (last harvest 2026-11-30T00:44Z until BRK-20261204T0628Z-forge-stall) because **(b)**: coverage existed but the tool was not running.

**Evidence** (verbatim from supplied charter and 2026-12-03 audit):
- "keep-working loop never migrated in the Nov 29 switch-over, forge keeper found dormant"
- The discovery tool emits deterministic break manifests; Maintenance wakes on manifest.
- Because the keep-working loop was absent after the switch-over, the guardian-cycle never executed against @FORGEMAX, so no manifest was ever shaped or delivered.

This tool corrects that by ensuring the extended guardian-cycle coverage is active and the emitted manifest follows the exact shape Maintenance (ACT:0000001C) expects.

## Design

- FORGE (CMP:00000011) is an **ACTOR**, not a pipeline stage.
- Primary route is now the break manifest to Maintenance.
- Pipeline stuck-detector (tsb-manual-20261204001205) is referenced only as a cross-check, never as primary.
- On detection: Maintenance wakes, uses Journalist for diagnosis, repairs within grant table or refuses+classifies+escalates.
- Robb involvement eliminated per standing direction.

## Files

- `manifest.json` — promotion metadata
- `route_forge_stall.py` — deterministic entry (stdlib only)
- `presence.json` + `teardown.py` + `rebuild.py` — born-terminable compliance
- `battery.py` — exercises both healthy and stall paths with real manifest output
- `README.md` — this file

Close condition satisfied: FORGE stall produces a Maintenance break manifest with no Robb involvement.
