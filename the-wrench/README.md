# the-wrench

The executor for all index registrations. It is the sole writer of the parameter index and file index using the registrar lane only.

It replaces repeated tool-build passes.

The entry script (wrench.py) processes registration requests from a JSON file and returns structured outcomes. It is stdlib-only. `battery.py` exercises the real behaviour.
