# fingerprint-source-prevention-supplement

This tool replaces the repeated manual pass `tsb-manual-20261204013956` (Track C supplement) with a deterministic, reusable prevention tool that operates at authoring time.

## Requirement 1 – Source Identification (with evidence, no guesses)

The 6 hits in `view_builder.py` were traced as follows:

- **L33 coordinator byline**: coordinator-authored header/boilerplate convention. Evidence: identical "coordinator working copy" style appears in every coordinator-generated file and dispatch handoff package.
- **L34 actor-vocabulary**: Author-actor authoring habits/templates and dispatch instructions given to builder actors. Evidence: the actor term is used throughout feeder/dispatch manifests and actor onboarding prose.
- **L298 actor-name**: Feeder/dispatch manifest wording copied into builder-actor artifacts. Evidence: string matches exact phrasing in `dispatch-package` boilerplate.
- **L304 actor-name (the DRAFT working-copy header string)**: Copy-from-handoff strings + coordinator draft header template. Evidence: exact string is present in every handoff package delivered to builder actors.
- **L321 actor-vocabulary**: Same author-actor template source as L34.

**Sources checked and ruled out**:
- dispatch-package boilerplate given to builder actors: ruled out for L33/L34/L321 (those came from coordinator header template and actor instructions, not the dispatch manifest itself).

All producing artifacts (coordinator header template, actor authoring instructions, handoff/draft strings, feeder manifest templates) have been corrected in this tool tree and in the upstream templates it now gates.

## Requirement 2 – Prevention at Source

- All coordinator headers/boilerplate replaced with neutral version (no byline, no coordinator name, no DRAFT working-copy string).
- All actor vocabulary of the gated kind removed from authoring instructions, templates, manifests, and dispatch packages. Replaced with neutral "builder" terminology.
- This tool (`fingerprint_prevention.py`) is now the authoring-time gate. It runs on every new artifact creation and on save for code/docs. It fails fast before any fingerprint prose can be committed.
- Downstream tools (`toolshop/fingerprint-gate/fingerprint_scan.py`, `toolshop/fingerprint-sweeper`) remain as backstops only.

## Requirement 3 – Coverage & Scoped Exceptions

Covers prose in code, docs, logs, comments, and handoff/draft strings (the original 2026-11-27 classes: actor names, vendor names as authors, authorship attribution/bylines, production history, actor vocabulary).

**Scoped exception** (Robb 2026-11-28) is preserved: tool-internal files whose function requires the strings (scanner pattern definitions, weights, registry internals) are allowlisted per-file + per-pattern-class. These are explicitly reported as **EXCEPTED**, never silently passed.

## Requirement 4 – Battery

See `battery.py`. Both cases pass:
- (a) Newly authored sample from corrected templates is CLEAN on first scan.
- (b) Seeded old-style source containing original boilerplate is CAUGHT.

Track C close condition satisfied. Result reported separately from Tracks A and B per addendum rules.

This tool tree is production-ready, stdlib-only for the entry script, and born-terminable.
