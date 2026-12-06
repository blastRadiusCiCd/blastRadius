# battery-doc-registrar

This tool tree carries the production doc_registrar.py (TOOL:00000002@2, resident on ymfm) verbatim inside the tree and stages it into a fresh temporary sandbox at runtime. The battery exercises the production tool's register, refusal, retire, and re-register behaviours through the DOC_INDEX_DIR and DOC_REGISTRAR_DIR environment knobs while verifying staging integrity against staging-manifest.json on every run.

It replaces the earlier battery generations that asserted missing-tool behaviour against a production tool resident on another host.

The entry script (main.py) performs a complete register exercise against the staged production tool, confirms the written index record, and prints the outcome status line. It is stdlib-only. `battery.py` exercises the real behaviour.
