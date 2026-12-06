# voting-no-fallback-rule

This tool implements the deterministic validation of the **voting-no-fallback-rule** established by Robb's ruling on 2026-12-04 16:30 CST.

## What it replaces

It completely replaces the repeated manual pattern previously tracked as:

> kind=amendment subject=voting-no-fallback-rule fingerprint=None

Occurrences: 1 (tsb-manual-20261204163103). All future validation is now performed by this tool.

## Rule (verbatim from ruling)

- Voting is NON-SUBSTITUTABLE: each designated voter casts an independent ballot.
- One voter's ballot must never be filled by another voter.
- If a voter cannot proceed, their ballot PARKS incomplete and resumes when the voter can.
- A ballot that never completes is recorded as an incomplete ballot.
- The generic Elon→fallback-voter row must carry an applies-to that EXCLUDES the voting work type.
- The consolidation pass/fail check verifies no fallback route exists for voting.

Evidence cited: vote-005 partial ballots (the fallback voter 724/724, Elon 125 with 429 parked, etc.) and cross-voter agreement rates (~59-60%) demonstrate why independence must be preserved.

## Usage

```bash
python validate.py routing-index.json
```

Emits `compliance-report.json` and exits 0 only when the rule is satisfied.

This tool is born-terminable, built for the phone side, and promoted to phone.
