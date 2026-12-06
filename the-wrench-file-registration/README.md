# the-wrench-file-registration

This tool is the dedicated registrar for file-index.acl. It implements the register_file action with fail-closed validation per RULE-ALL-009 (register before citation), RULE-ALL-010 (readable bit and basename agreement), and RULE-ALL-011 (validation and read-back verification).

It replaces the predecessor identity-mismatched build (tsb-manual-20261205210300) and all prior manual or embedded appends to the file index. The tool allocates sequential FILE: keys (counting retired rows), enforces path resolution under FILE_REG_ROOT or workspace ascent, writes a single canonical row only after all checks pass, verifies the row by re-reading and path resolution, and logs Shape A.

All battery cases exercise real subprocess invocations against a sandboxed index and file root.
