# repscan-priority-stall-return-check

This tool replaces the coordinator-activity pattern executed by the coordinator session for priority stall detection on return artifacts.

It implements the full behaviour specified in the registered specification (priority-stall-return-check-SPEC.md): given an expected-items file and a pen OUTPUT directory, it identifies which items lack a matching -RESULT or -RETURN file, emits the exact historical PRIORITY STALL or NO STALL line, and outputs a structured JSON report.

The tool is born-terminable and follows all current build standards.
