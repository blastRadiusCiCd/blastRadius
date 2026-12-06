# battery-guardian

The tool exercises the guardian production tool under sandbox isolation or explicitly reports its absence at the real path. It replaces the previous self-referential battery pattern.

The entry script (main.py) reports the guardian tool status at its production location and attempts invocation with a sandboxed HOME when the tool is present. It is stdlib-only. `battery.py` exercises the real behaviour.
