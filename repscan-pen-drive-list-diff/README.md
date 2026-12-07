# repscan-pen-drive-list-diff

This tool deterministically replaces the manual `pen-drive-list-diff` operation that appeared 874 times in the Phoenix activity log (subject=pen-drive-list-diff, fingerprint=35ae592ee1160026).

It consumes two plain-text file listings (`previous.list` and `current.list`) and emits:

- `diff.json` — added/removed arrays plus statistics
- `summary.txt` — human-readable report

**Replaces:** pen-drive-list-diff (all staffed Phoenix passes performing this comparison by hand)

**Author:** grok (per charter tsb-948ca50f)

**Lifecycle:** born-terminable
