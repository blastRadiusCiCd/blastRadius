# rules-index-compliance-audit

This tool replaces the repeated manual pass shape (tsb-manual-20261204175409) for RULES-INDEX COMPLIANCE AUDIT with a deterministic, judgment-free tool.

It implements the exact spec from the charter:
- Input: Phoenix turn/tool-call transcripts (JSON).
- Scoring: PASS only on turns whose *first* tool action reads ~/indexes/rules-index.json (or successor). No-tool turns are explicitly OUT_OF_SCOPE.
- Output: compliance-ledger.json (per-turn verdicts + running percentage) and phoenix defect log entries for every MISS.
- Reads only; never modifies transcripts.
- v1 audits Phoenix (ACT:00000004) only.

The tool was authored to satisfy the close condition on the 2026-12-04 flip-continuation chat and the main chat.

See manifest.json for pipeline metadata and battery.py for behavioural tests.
