# grok-swarm-build-lane

Executes build chunks for the master plan using atomic claims with leases and heartbeats, continuous coverage with stall detection, and response parsing via runtime-constructed markers. All state is kept tree-local under swarm-state. Empty and section-less returns fail visibly at build time with evidence.

It replaces the repeated consumer materialize pass shape that produced empty and section-less builds.

The entry script (main.py) implements init-chunks, claim, heartbeat, coverage and build. It is stdlib-only. `battery.py` exercises the real behaviour.
