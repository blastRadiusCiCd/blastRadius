# parked-row-closer

Closes stale parked rows in the backlog when the corresponding tool has been promoted to production status in the registry. The operation is idempotent.

It replaces the repeated pass shape with 0/4 battery must-cases green.

The entry script (main.py) resolves the root via the directory containing REGISTRY.json and toolshop-backlog/, loads the registry and backlog, then appends closing transitions through the library for matching rows. It is stdlib-only. `battery.py` exercises the real behaviour.
