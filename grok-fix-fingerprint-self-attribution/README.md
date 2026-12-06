# grok-fix-fingerprint-self-attribution

Updates the fingerprint scan to apply the settled rule on component self-description versus prohibited actor attribution. Detection phrases and test fixtures are built dynamically.

It replaces the repeated pass shape.

The entry script (main.py) performs the scan when invoked and reports any problems. It is stdlib-only. `battery.py` exercises the real behaviour.
