# tsb-0b714edb

Scans the activity log for maintenance-rework entries whose subject is tsb-0b714edb and emits a deterministic status with recommendation for the actor or session. 

It replaces the repeated manual maintenance-rework passes.

The entry script (scan.py) parses the JSONL log, counts matching entries, writes the result JSON and markdown report, and prints the outcome. It is stdlib-only. `battery.py` exercises the real behaviour.
