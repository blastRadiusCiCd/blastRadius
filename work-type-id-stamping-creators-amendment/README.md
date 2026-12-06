# work-type-id-stamping-creators-amendment

This tool replaces the repeated manual pass shape (tsb-manual-20261204162251 and its predecessor tsb-manual-20261204161857) with a deterministic, battery-tested implementation.

## What it does
- Enumerates every work-creating actor from the function→actor table in the routing/work index (13 creators as of 2026-12-05).
- Inserts the stamping rule into each creator's charter/standing instructions.
- Updates the Frame v3 payload template so every packet states the rule.
- Updates all courier charters (cami, elon, tom and successors).
- Produces a verification report and count file for pipeline consumption.

The rule is now part of every creator's standing orders and is grep-verifiable.

A creator NOT on the enumerated list that creates unstamped work constitutes a coverage finding.

This tool is born-terminable and ships to the phone.
