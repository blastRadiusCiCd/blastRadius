# work-type-registration-env-repair

This tool registers the `launch-environment repair` work type (holder `ACT:0000001C`) as a founding entry in the work type index seed.

It replaces the repeated manual pass `tsb-manual-20261205130303` (and the underlying repeated pattern `kind=tool-build subject=work-type-registration-env-repair`).

**Charter compliance**
- Exactly follows Robb ruling 2026-12-05 13:00 CST.
- Row lands only as a seed entry when the work type index is built.
- Row is not recorded as live before the index exists.
- Values taken exclusively from recorded machine configuration.
- No tool code changes (those remain on the evaluator → build pipeline path).
- First case: BRK-20261205T185538Z-forge-maxout-ssl-crash.
- Paired with grant-13 pattern (holder ACT:0000001C).

The tool is born-terminable, ships its own copy of `bt.py` at tree root, and contains a layout-independent battery that passes in both production toolshop layout and isolated temporary trees as well as the boot-camp layout using a folder literally named `tree` (tsb-wtrenvr3).
