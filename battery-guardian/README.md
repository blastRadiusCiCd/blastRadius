# battery-guardian (G-14b rework)

Carries the exact canonical guardian.sh (bash watcher) staged from ymfm together with its staging manifest. 

The main entry performs a complete isolated exercise of the real production script: it rewrites only the workspace line, creates all six guard stubs and the daemon-health stub, executes the tool in --once mode, and emits the shape-A cycle line plus invocation record.

The battery runner verifies staging integrity, correct log shape, full guard and daemon-health invocation, strict sandbox isolation via before/after tree snapshots, and hygiene by confirming no fixture files appear in any inbox-style directories.

All paths are derived from the tree root via relative resolution. No home-path constructors, no tilde expansion, and no missing-tool strings are used. Complies with H2 rules and the verification gate.

Follows the master plan as superseded by the Round-3 addendum.
