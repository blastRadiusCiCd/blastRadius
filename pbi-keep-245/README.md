# pbi-keep-245

This tool replaces all repeated manual passes of type `tsb-manual-20261204170000-245` (Power BI reconciliation test, pre/post aggregate results, zero collateral damage).

It implements a fully deterministic, born-terminable verification that pre- and post-migration aggregates are identical. The tool is invoked via the standard promotion pipeline and produces a machine-readable reconciliation report and status.

**Acceptance criteria**: identical to those defined in JEWEL-SPEC-245.md (exact numeric match on all aggregate keys; any difference constitutes collateral damage).
