# pbi-keep-246

This tool replaces the repeated manual pass shape `tsb-manual-20261204170000-246` (exemplar dashboard indexing, layout frequency distributions).

It implements JEWEL-SPEC-246 in full: consumes an exemplar list and item-241 parsed layouts, normalizes layout patterns into a grid, computes deterministic frequency distributions (visual types, positions, sizes, slicer/nav placement), and emits a read-only `pbi_layout_index.json`. Every exemplar is accounted for; distributions reconcile to underlying records; output is byte-identical on re-run.

The tool is born-terminable, battery-tested, and passes all promotion gates including fingerprint and cycle test.

**Entry point:** `index_exemplars.py` (stdlib only)  
**Invocation:** as declared in `manifest.json`
