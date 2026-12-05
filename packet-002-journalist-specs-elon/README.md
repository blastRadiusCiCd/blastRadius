# packet-002-journalist-specs-elon

This tool is the deterministic replacement for the repeated manual passes of kind=spec subject=packet-002-journalist-specs-elon (tsb-manual-20261204165735).

It implements the full charter delivered by Robb on 2026-12-04, including the explicit instruction to propose a concrete definition for G2 (aql-state producer) and flag the open decision.

## Delivered Specifications
- `output/g2-aql-state-producer.spec.md` (with proposed definition and flagged open decision)
- `output/g3-dead-index-registration.spec.md`
- `output/g4-holds-register.spec.md`
- `output/g5-pen-expiry-source.spec.md`

The tool is born-terminable, uses only stdlib in its entry point, ships to the phone destination. It passes its own `battery.py` validation.

Replaces all prior manual authoring work on PHX-PACKET-002 Journalist gap fixes.
