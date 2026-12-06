# acl-aql-default-nonhuman-supplement

This tool replaces the repeated manual pattern:

```
kind=amendment-supplement subject=acl-aql-default-nonhuman-supplement fingerprint=None
```

with a deterministic, born-terminable intake tool.

## Purpose

Implements the Robb ruling (2026-12-04 01:41 CST) that **any artifact that does not need to be human-readable shall be authored in ACL/AQL form**. Prose is reserved exclusively for artifacts with a genuine human reader.

This is a Track C source-prevention mechanism: ACL/AQL rows structurally cannot carry bylines, actor names, vendor prose, or production-history wording. Prevention occurs by format choice upstream of any fingerprint scan.

The tool:
- Analyzes build sources
- Applies the default-format rule
- Produces a disposition report per source (convert / retained_as_prose / already_compliant)
- Records the exact promotion path used for any minted ACL/AQL code (never shortcut minting from raw prose)
- Outputs machine-readable evidence for the tsb-rework build

Fully compliant with all five requirements in the charter `tsb-manual-20261204014200.md`.

**Author**: Robb  
**Destinations**: phone  
**Part of**: tsb-rework (merges with Tracks A, B, and C at consumption time)
