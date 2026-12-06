# weights-v2-probes

This tool replaces every occurrence of the repeated manual pattern:

    kind=fix subject=weights-v2-probes fingerprint=None

## Purpose
Executes the 108 evidence-gap probe specifications contained in
`toolshop/weights/probe-specs.jsonl`. Only free and tool tier probes
are processed. Each probe is run against its corresponding unweighted
implementation to capture deterministic success/failure and precise
wall-clock duration. The resulting evidence is written to
`probe_results.jsonl` for use by weights adapters.

Paid-tier probes are explicitly skipped (they require a filed reason).

## Files
- **manifest.json** – promotion pipeline metadata
- **weights_v2_probes.py** – deterministic stdlib-only entry point
- **presence.json** + **rebuild.py** + **teardown.py** – born-terminable compliance
- **battery.py** – exercises real probe execution behaviour
- **README.md** – this file

## Usage
```bash
python weights_v2_probes.py
# or
python weights_v2_probes.py --probes /path/to/probe-specs.jsonl --output results.jsonl
```

All behavior is deterministic, uses only the Python standard library, and
conforms to the born-terminable standard.
