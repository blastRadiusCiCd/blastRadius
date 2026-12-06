# battery-daemon-health

The tool exercises the daemon-health tool in a sandboxed environment to verify its real behaviour and hygiene compliance.

It replaces the repeated pass shape for daemon-health.

The entry script (main.py) sets up a sandboxed HOME, stages the target tool, invokes it, and reports the outcome. It is stdlib-only. `battery.py` exercises the real behaviour.
