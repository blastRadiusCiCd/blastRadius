# repscan-git-workflow-run-failure

This tool is the deterministic replacement for the repeated `git-workflow-run-failure` pattern (fingerprint `5534f99518e65652`) observed in 3 occurrences.

It ingests a GitHub `workflow_run` failure event and emits a structured JSON report containing:
- Standardized failure category (timeout, test_failure, build_failure, permission_error, etc.)
- Contextual metadata
- Actionable remediation recommendation

The tool uses only Python stdlib and follows the born-terminable contract.

**Replaces:** Repetitive manual triage of GitHub Actions workflow failures previously performed in passes such as run-46319841506, run-46319808920, and run-46319781354.
