# blastRadius

CI battery runs for the fleet's tools: every suite under `batteries/` runs its checks on each push, or on demand from the Actions tab (workflow "batteries" → Run workflow).
Results appear in the workflow run log as a per-suite PASS/FAIL summary, and each suite's RESULTS.txt is uploaded as the `battery-results` artifact.
