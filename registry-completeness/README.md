# registry-completeness

This tool implements deterministic registry completeness validation for the entire toolshop tree. It replaces the repeated manual classification pattern `kind=None subject=None fingerprint=None` with a production-grade, stdlib-only checker.

## Purpose
- Every directory under the toolshop root must contain a `REGISTRY` (or `REGISTRY.md`) file **or** be explicitly classified as exempt.
- `arch_index` unregistered-dir defect count must reach exactly zero.
- The tool is born-terminable and ships with a battery exercising real behavior.

Accepted: C-TDIR/C-TOOL series satisfied, defect count 0.
