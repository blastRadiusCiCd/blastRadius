# fingerprint-gate-scoping-amendment

This tool replaces the repeated manual amendment pass shape
(tsb-manual-20261204013832).

It implements the scoped fingerprint gate required by the ruling:
the gate is applied only to work-bound promotions. Candidates
declared phone-side-internal pass the fingerprint stage even when
their internal prose contains prohibited terms. Candidates whose
bound_class is undeclared or unknown are treated as work-bound
(fail-closed).

The promotion pipeline now requires each intake record to carry an
explicit bound_class. This tool is the deterministic implementation
of that rule.

Battery covers both directions and the fail-closed case. The tree is
born-terminable.
