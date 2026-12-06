# weights-fix-cadence-chain-end

This tool replaces every occurrence of the repeated manual pass shape:

- kind=`ladder-ratification-2026-11-29`
- subject=`weights-fix-cadence-chain-end`

with a deterministic, born-terminable tool.

## Purpose

Implements **W-FIX-2**: align `weights-v2` updating to the `chain-end`/`on-close` cadence using watermarked increments. Weights are frozen for the entire duration of any routing decision. The tool records S5 and S10 states explicitly.

The tool is fully self-contained, uses only the Python standard library in its entry point, follows the born-terminable contract, and ships to `phone`.

See `manifest.json` for the formal interface and `battery.py` for live behaviour verification.
