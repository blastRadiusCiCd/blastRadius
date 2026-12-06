# pbi-keep-247

This tool replaces all future manual `tsb-manual-20261204165909` passes that implemented the time-intelligence template library (calendar joins, period-over-period DAX) from Jewel-SPEC-247.

It produces a deterministic, version-controlled `time_intelligence_library.md` containing the exact calendar design, DAX patterns, and usage guidance specified in the original spec. The output is intended for direct inclusion in Power BI semantic model documentation and development workspaces.

**Born-terminable**: `rebuild.py`/`teardown.py` wrappers are provided. `battery.py` validates real behavior.
