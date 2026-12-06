# all-agents-index-duties

This deterministic tool replaces the repeated manual pass shape `tsb-manual-20261204164122` (and all future occurrences of the "ALL AGENTS READ THEIR DUTIES FROM THE INDEX" amendment).

It enforces the design specified in the charter:
- Every charter is reduced to identity, ACT ID, and index pointers only.
- All embedded duty text, rules, function descriptions, or routing information is stripped on sight.
- The indexes (rules, function helper table, routing) become the sole source of truth.
- A validation report is emitted proving the close condition (zero copied duty text).
- Supports the packet rule-ID stamping model.

The tool is born-terminable, battery-tested, and ready for promotion into the intake pipeline.
