# dashboard-kernel

## Purpose

This tool is the result of INDEX LOOP cycle 1, item IL-04: **Dashboard consolidation**.

It places `agents-panel`, `imperatives-panel`, `dashboard-keeper`, `dashboard-manager`, and `local-dashboard-gen` behind **one kernel contract**.

**One generator of record per payload. `agents.json` is the sole bus payload.**

## What it replaces

It eliminates the repeated anti-pattern:

```
kind=None
subject=None
fingerprint=None
```

with deterministic, well-formed dashboard payloads containing proper metadata, panels, and state.

## Usage

```bash
python kernel.py [path/to/payload.json]
```

The tool is born-terminable, includes a full battery test exercising real behaviour, and uses only Python standard library.

**Author:** Robb  
**Destinations:** phone
