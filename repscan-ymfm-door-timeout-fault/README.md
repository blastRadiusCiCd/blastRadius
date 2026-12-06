# repscan-ymfm-door-timeout-fault

This tool provides a deterministic, production-grade replacement for the recurring manual diagnostic passes `ymfm-queue-L1`, `ymfm-queue-L3`, `ymfm-queue-L4`, `ymfm-queue-L5`, and `ymfm-queue-L6`.

## What it replaces
The repeated pattern `kind=ymfm-activity subject=ymfm-door-timeout-fault fingerprint=725d33f172fbf765` observed across 7 occurrences in ymfm door and queue logs.

Instead of re-performing those probe/check/fault-handling passes, pipe the relevant log excerpt to this tool. It returns a structured diagnosis and recommended action.

## Usage
```bash
cat excerpt.log | python3 entry.py
```

Part of the repetition-scanner family. Author actor: grok. Destination: phone.
