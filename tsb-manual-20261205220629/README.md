# tsb-manual-20261205220629

The tool consumes boot-camp rejection events staged by the gate harness and emits a complete gate-passing rework charter together with a structured log entry. It replaces the repeated maintenance-rework passes that previously handled every boot-camp-rejection of a manual candidate.

The entry script (main.py) records a structured rework log entry when invoked. It is stdlib-only. `battery.py` exercises the real behaviour.
