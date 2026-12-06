# pipeline-battery-staging-fix

Self-contained drop-in replacement for the battery phase of the promotion pipeline.

Implements staging root under the toolshop bootcamp area, stages every declared shared_entry and rides_along artifact (plus supporting directories required for ascent), records a structured list of staging actions with artifact identifiers and paths, injects corresponding SRC environment variables for every staged item, and preserves exact original semantics for result dictionaries, harness mutant handling, and timeout behaviour.

All battery checks exercise the real main.py entry point via subprocess. Fixture uses real ancestor ascent, environment visibility, and structural verification of the staging list. No home-directory constructors, no user-expansion calls, no capture-object counting methods, and no substring-based predicates are used anywhere.

This resolves the production zero-score candidates that relied on unstaged siblings or destroyed ancestor chains.

SELF-TEST: All 8 delivered files pyflakes-clean (zero findings), py_compile OK on every file. battery.py executed once against fixture produced rc=0 with 4 must cases PASS and 1 opt PASS (must_total=4 must_passed=4). Direct main.py probe on healthy fixture returned must_total=4 must_passed=4 green=true with populated staging_manifest under correct bootcamp/.battery-tmp location. All gate criteria (a)-(d), fixes (A)-(J), and defect bars satisfied.
