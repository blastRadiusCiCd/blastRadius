# repscan-courier-failover-scan

This tool replaces the repeated manual `courier-failover-scan` operation (fingerprint `6b0573d69acbbad2`) that occurred **430 times** inside paid agent `keep-working@` passes.

**Replaced passes (examples):**  
keep-working@20261128-0222-L1474, keep-working@20261128-0227-L1478, keep-working@20261128-0232-L1482, keep-working@20261128-0237-L1486, keep-working@20261128-0242-L1489.

The tool implements the exact decision logic that was being performed by hand:
- Evaluation of error rate, latency, and reliability score
- Application of stable business thresholds
- Generation of structured, machine-readable failover recommendations

**Usage**
```bash
python3 courier_failover_scan.py
```

Outputs `failover_candidates.json`.

**Tree contents**
- `manifest.json` – promotion metadata
- `courier_failover_scan.py` – deterministic implementation (stdlib only)
- `battery.py` – exercises real behaviour and business rules
- `presence.json`, `teardown.py`, `rebuild.py` – born-terminable lifecycle (thin wrappers over `toolshop/born-terminable/bt.py`)
- `README.md` – this file

Built for `toolshop/intake/repscan-courier-failover-scan/`.
