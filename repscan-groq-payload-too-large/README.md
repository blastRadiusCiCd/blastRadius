# repscan-groq-payload-too-large

This tool replaces all previous manual `courier-L100`, `courier-L103`, `courier-L158`, `courier-L170`, `courier-L175` and the remaining 11 courier passes that handled the deterministic pattern:

- kind=checker-activity
- subject=groq-payload-too-large
- fingerprint=5e0daae5b3f05cf5

## Behaviour
When presented with a checker-activity record that triggered a Groq payload-too-large error, the tool:

1. Loads the activity record.
2. Extracts the offending content (prompt, log, or full record).
3. Deterministically partitions it into chunks guaranteed to fit within Groq API payload limits.
4. Emits `result.json` (manifest) and a `chunks/` directory containing individually processable pieces.

The tool is built to born-terminable standards and ships with a live battery test. Only Python standard library is used.
