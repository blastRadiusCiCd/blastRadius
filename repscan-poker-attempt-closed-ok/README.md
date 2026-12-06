# repscan-poker-attempt-closed-ok

This tool provides a deterministic, production-grade handler for the exact poker-activity shape that previously triggered 14 identical ad-hoc poker-L* passes.

**Replaced pattern**
- kind: `poker-activity`
- subject: `poker-attempt-closed-ok`
- fingerprint: `55fd4591d15a048e`

The tool implements the settled "closed OK" semantics for this shape, returns a standardized success outcome, and is promoted to the phone destination per the intake pipeline contract.

All future occurrences of this poker pattern will be routed to this tool instead of the previous poker passes.
