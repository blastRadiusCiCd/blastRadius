# battery-log-registrar (G-14f, tsb-g14fr4)

Verification battery for the dedicated sole-writer of the LOG and SHAPE indexes.

Carries byte-exact copies of the canonical production sources from the ymfm residency host (verified by staging-manifest.json). The main entry performs a single bounded exercise of shape_register followed by register inside an isolated temporary sandbox, then prints the required LOG line. The battery script runs the five mandatory cases against the real tool binary using only the documented environment knobs.

All sandbox writes remain inside the TemporaryDirectory. No persistent files are left outside the tree. Every subprocess is called with an explicit timeout; a timeout is always a CASE failure.

This tree satisfies the superseding Round-3 addendum, the G-40 residency statement, and every defect bar.
