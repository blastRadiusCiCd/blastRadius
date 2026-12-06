# repscan-sentinel-actuation-fired

This tool replaces all manual passes on the repeated sentinel shape:

    kind=sentinel-activity subject=sentinel-actuation-fired fingerprint=40f4e69d1c8358c8

(81 occurrences; example passes: actuation-L33, actuation-L39, actuation-L97, actuation-L98, actuation-L103).

Instead of a human pass the intake pipeline now invokes this deterministic tool. The tool logs the event under `~/workspace/logs/repscan-sentinel-actuation-fired.log` and emits a phone notification stating that the actuation has been processed and no manual review is required.

The tool tree conforms to the born-terminable standard (presence.json, thin teardown/rebuild wrappers, cycle-tested battery).

**Replaces:** repetition-scanner/sentinel-activity (the listed fingerprint).
