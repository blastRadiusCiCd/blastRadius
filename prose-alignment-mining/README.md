# Prose Alignment Mining

This tool replaces the repeated manual passes (tsb-manual-20261204014943) for prose-alignment-mining.

It implements the full charter delivered 2026-12-04:

- Layered matching over system prose only: (a) exact raw hash, (b) normalized hash (case/whitespace/punctuation canonicalized), (c) mechanical fuzzy (token overlap + shingle + difflib ratio, blocked by surface/subject-stem), (d) local embedding stub, (e) LLM interpretation **only** for surfaced candidate clusters with explicit negation-flip and direction check.
- Output per cluster: match %, member list, proposed canonical, nuance parameters (never flattened).
- Canonical registry: stable tombstoned IDs, versioned, raw+normalized hash fingerprint inside record. Minting follows Arrival→Logged→Checked→Minted path. Supersession only.
- PHASE 1: system-emitted prose (packets, templates, status strings, boilerplate). Seat-generated prose, evidence, and dissent are preserved verbatim.
- Clusters below repetition threshold (>=3) are not canonicalized.
- Threshold bands taken from analysis as UNRATIFIED working defaults.

Includes mandatory battery cases:
- Negation-flip that must NOT cluster as same-meaning.
- Verbatim-preservation case.
- Canonical supersession case.

First run seeds registry with top high-traffic clusters from the measured corpus. Report includes bytes/tokens saved against the analysis baseline.

All code uses Python stdlib only.
