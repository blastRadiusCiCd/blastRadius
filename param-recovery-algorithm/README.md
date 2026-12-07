# param-recovery-algorithm

Implements the full G-35 charter and tsb-paramr3 plan item for recovery of the 44 missing param-index rows.

**Key properties**
- Self-contained: 44-slot classification table (owner, COMMON/ONE-OFF, evidence, recoverable flag, exact reason for IDX:00000088) is embedded.
- All paths resolved exclusively via Path(__file__).resolve().parent/workspace.
- Classification driven by per-slot table (no fragile prefix chains).
- COMMON rows reconstructed from verified exemplar (IDX:0000009F); ONE-OFF rows from owner manifest/charter only.
- Every recovered row receives proof-by-load verification before journal registration.
- IDX:00000088 reported in unrecoverable list with charter-exact reason; no row text is fabricated.
- Permanent artifacts: compiled param index (regenerable) and append-only registration journal.
- Registration exclusively through the-wrench registrar lane.
- META:00000015 remains a visible gap and is never touched.

The tool exits zero on success. `battery.py` runs the real main.py and derives all 7 verdicts from the produced report and artifacts. Cosmetic mutants remain green; semantic mutants fail as required.

Satisfies every original charter close condition and boot-camp gate.
