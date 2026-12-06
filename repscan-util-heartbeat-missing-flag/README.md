# repscan-util-heartbeat-missing-flag

This tool replaces the repeated manual passes (`util-L8`, `util-L9`, `util-L10`, `util-L11`, `util-L12`) for the repetition-scanner pattern:

- **kind**: utilization-activity
- **subject**: util-heartbeat-missing-flag
- **fingerprint**: d03d62f8f1cf1516

It automatically inserts the missing `flag=True` argument into `heartbeat()` and `util.heartbeat()` calls.

The fix is deterministic, uses only stdlib, and is exercised by `battery.py`.

**Usage**

```bash
python3 main.py < snippet.py
```

Part of the intake pipeline. Promoted to phone.
