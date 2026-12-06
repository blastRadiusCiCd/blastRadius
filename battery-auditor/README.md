# battery-auditor

The battery-auditor tool exercises the auditor tool with concrete cases in a sandboxed environment to verify its real behaviour against the current contract.

It replaces the repeated pass shape that produced no materializable manifest.json.

The entry script (main.py) performs an audit when invoked and outputs both human-readable status and structured JSON. It is stdlib-only. `battery.py` exercises the real behaviour.
