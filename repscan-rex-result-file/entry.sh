#!/usr/bin/env bash
# repscan-rex-result-file/entry.sh
# Stdlib-only (bash + jq) deterministic intake tool.

set -euo pipefail

INPUT_FILE="${1:?INPUT_FILE argument is required}"
OUTPUT_DIR="${2:?OUTPUT_DIR argument is required}"

if [[ ! -f "$INPUT_FILE" ]]; then
    echo "ERROR: Input file does not exist: $INPUT_FILE" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

# Validate JSON
if ! jq -r '.' "$INPUT_FILE" >/dev/null 2>&1; then
    echo "ERROR: Input file is not valid JSON: $INPUT_FILE" >&2
    exit 1
fi

# Validate artifact identity
kind=$(jq -r '.kind // ""' "$INPUT_FILE")
subject=$(jq -r '.subject // ""' "$INPUT_FILE")

if [[ "$kind" != "rex-activity" || "$subject" != "rex-result-file" ]]; then
    echo "ERROR: Wrong artifact identity. Got kind=$kind subject=$subject, expected rex-activity / rex-result-file" >&2
    exit 1
fi

fingerprint=$(jq -r '.fingerprint // "unknown"' "$INPUT_FILE")

# Normalize: add intake provenance while preserving original content
jq '. + {
  "intake_tool": "repscan-rex-result-file",
  "intake_timestamp": (now | todateiso8601)
}' "$INPUT_FILE" > "$OUTPUT_DIR/normalized_result.json"

# Write processing metadata
cat > "$OUTPUT_DIR/processing_metadata.json" << EOF
{
  "tool": "repscan-rex-result-file",
  "original_fingerprint": "$fingerprint",
  "status": "validated_and_normalized",
  "processed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

echo "repscan-rex-result-file: successfully processed $(basename "$INPUT_FILE") → $OUTPUT_DIR"
exit 0
