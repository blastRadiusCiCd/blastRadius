#!/bin/bash
set -euo pipefail

# stdlib-only entrypoint for repscan-git-batteries-workflow-run.
# Delegates to main.py which contains the real implementation.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "${1-}" && -f "$1" ]]; then
    exec python3 "$SCRIPT_DIR/main.py" "$1"
else
    exec python3 "$SCRIPT_DIR/main.py"
fi
