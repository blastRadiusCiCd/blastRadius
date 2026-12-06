# autofeeder-fix-weights-gate-filing

Deterministic tool implementing the AF-FIX-5 weights-matrix gate before filing paid manifests.

## What this tool replaces

It completely replaces the repeated `kind=ladder-ratification-2026-11-29` / `subject=autofeeder-fix-weights-gate-filing` pass shape (1 occurrence, $0.0000 spend to date) with a born-terminable, battery-tested tool.

**Rules enforced:**
- Class competence < 2.0 → skip the paid executor
- Coordinator-only classes → never filed to the paid executor
- Record S12

See `main.py` for the gate logic and `battery.py` for live verification.
