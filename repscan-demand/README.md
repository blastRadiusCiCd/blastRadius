# repscan-demand

The repscan-demand tool scans the work index for build demands that lack subject and fingerprint values and projects them into a dedicated sheet used by the representative scan consumer.

It replaces the repeated kind=build subject=None fingerprint=None pass.

The entry script (main.py) projects matching demands into a JSON sheet under the sheets directory when invoked. It is stdlib-only. battery.py exercises the real behaviour.

All paths resolved via __file__ ascent. Archive round-trip preserves every declared seed. No undeclared residues.
