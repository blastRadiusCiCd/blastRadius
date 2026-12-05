# routing-index-consumer-enumeration

This tool replaces the repeated manual pass `tsb-manual-20261204163308` (Consumer Enumeration Leg of the Robb challenge, 2026-12-04).

It systematically enumerates every component that makes a routing, seat_order, caps, kind, grant, or destination decision, produces a canonical `consumer-registry.json`, and asserts the absence of live decision tables outside the index (the consolidation pass/fail).

The generated registry is the authoritative source used by the routing-index build. Any consumer discovered later that is not present in the registry is a coverage-checker finding.
