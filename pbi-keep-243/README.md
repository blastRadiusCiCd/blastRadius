# pbi-keep-243

Deterministic tool that generates the Power BI semantic model for item 243 using Tabular Editor CLI from a structured JSON specification.

## What this tool replaces

This tool fully replaces the repeated manual pass `tsb-manual-20261204170000-243` (and all associated coordinator QA manual steps) that performed model-generation via Tabular Editor CLI from structured JSON spec as defined in the completed packet-001 specification **JEWEL-SPEC-243.md**.

The manual process has been retired; all future model generation for this subject must invoke this tool.

## Interface

See `manifest.json` for the formal promotion-pipeline contract.

Basic usage:

```bash
python build_model.py spec.json
```

The tool is born-terminable and includes `battery.py` for validation.
