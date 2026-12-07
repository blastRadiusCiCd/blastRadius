# G-36 r3 — grok-fix-empty-build-machinery REWORK (tsb-g36r3)

Targeted fix for the spurious-name defect in `_extract_operative_names` ONLY. All other code from tsb-g36r2 attempt-2 carried unchanged.

The resolver now extracts exclusively:
* backticked identifiers;
* identifiers immediately following function/method/branch/class/def;
* identifiers immediately following Fix/fix/Implement/implement (with or without "the function"/"the method");
* any standalone snake_case token containing an underscore.

Plain English words after "the", "in", "must", "be", "packet", etc. are never extracted. Deduplication preserves order and is case-sensitive.

Consequences hold: dispatch_completeness_strict now resolves exactly the two fixture names (and inlines their verbatim source); naming a nonexistent function raises RuntimeError naming only that function. All defect bars satisfied. Battery green on real code, red on semantic/boot-camp mutants, green on cosmetic mutant.

Ready for adoption.
