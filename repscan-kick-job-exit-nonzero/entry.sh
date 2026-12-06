#!/bin/sh
set -e

JOB_ID="${1:-unknown}"
EXIT_CODE="${2:-1}"
LOG_CONTENT="${3:-}"

if [ -z "$LOG_CONTENT" ] && [ -f "./input.log" ]; then
    LOG_CONTENT=$(cat ./input.log)
fi

# Extract last 15 lines for diagnosis context (stdlib only)
LAST_LINES=$(echo "$LOG_CONTENT" | tail -n 15)

# Flatten + escape log lines so the JSON output stays valid
LAST_LINES_JSON=$(printf '%s' "$LAST_LINES" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr '\n' ' ')

# Default values
DIAGNOSIS="Job exited with code $EXIT_CODE"
SEVERITY="medium"
RECOMMENDATION="Review full job log and preceding kickrunner activity. Check for resource limits, dependency failures, or application errors."

# Pattern-based classification (extendable)
case $EXIT_CODE in
    137|9)
        DIAGNOSIS="Out-of-memory or SIGKILL (exit $EXIT_CODE)"
        SEVERITY="high"
        RECOMMENDATION="Increase memory allocation for this job class. Check OOM killer logs on the host."
        ;;
    143|15)
        DIAGNOSIS="Graceful termination / SIGTERM (exit $EXIT_CODE)"
        SEVERITY="medium"
        RECOMMENDATION="Verify timeout configuration. Job may need longer runtime or better signal handling."
        ;;
    1)
        if echo "$LAST_LINES" | grep -q -i "permission denied"; then
            DIAGNOSIS="Permission error (exit 1)"
            RECOMMENDATION="Check IAM credentials, file permissions, or service account used by the job."
        elif echo "$LAST_LINES" | grep -q -i "connection.*refused\|timeout"; then
            DIAGNOSIS="Network or dependency unreachable (exit 1)"
            SEVERITY="high"
            RECOMMENDATION="Verify downstream service health and network ACLs."
        fi
        ;;
    127)
        DIAGNOSIS="Command not found (exit 127)"
        SEVERITY="high"
        RECOMMENDATION="Container image or PATH is missing required binaries."
        ;;
    *)
        if echo "$LAST_LINES" | grep -q -E '(Traceback|panic|fatal|ERROR:)'; then
            DIAGNOSIS="Application-level crash (exit $EXIT_CODE)"
            SEVERITY="high"
        fi
        ;;
esac

# Produce structured output for phone destination
cat > ./output.json << EOF
{
  "finding": "kick-job-exit-nonzero: Job '$JOB_ID' exited with code $EXIT_CODE. $DIAGNOSIS.\n\nLast log lines:\n$LAST_LINES_JSON",
  "recommendation": "$RECOMMENDATION",
  "severity": "$SEVERITY",
  "tool": "repscan-kick-job-exit-nonzero",
  "replaces": "repetition-scanner/kickrunner-activity:ffd90e230824501c"
}
EOF

echo "repscan-kick-job-exit-nonzero: processed job $JOB_ID (exit $EXIT_CODE, severity=$SEVERITY)"
cat ./output.json
