# coverage-checker

This executor replaces all prior repeated manual passes that depended on an agent noticing gaps between live stores.

It directly compares the architecture index claims, maintenance grants, classifier ruleset, view registry, trigger registry and routing configuration. Any mismatch is filed as a break manifest to the maintenance inbox using the canonical break_filer mechanism.

The tool implements the six gap classes defined in the governing charter:

- Missing views (data present, no serving Journalist view)
- Never-fired steps (planned/indexed step with no trigger and no run record)
- Rule lag (grant without matching rule or rule without grant)
- Self-verified work (outcome verified only by its producer)
- Event-driven work lacking completion confirmation
- Unreachable components (actor or component with no inbound route)

All detection logic follows the exact per-class design carried in agent-system-notes/toolshop/coverage-checker-SPEC.md. Fixtures for each class plus a clean-system case are exercised by the battery.

The checker is triggered on architecture index fingerprint change or any modification to GRANTS, the ruleset, or view registry. It joins the daemon-health watched set.

No store checked by this executor is written to by it. Findings carry the compared values from both sides of each check.
