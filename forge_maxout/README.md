# forge_maxout

This tool replaces the repeated manual tsb-stall passes (tsb-stall-20261205-a4, MAINT-BRK-20261204T0628Z-forge-stall) and the pre-bootcamp shape in github-worker/forge_maxout.py.

It is a born-terminable, battery-tested, deterministic repair that uses the ssh-door to ymfm to clear stale lock/queue state and re-arm the 30m tick while respecting the post-fix disposition that the alert row remains OFF.

Promoted through boot camp only. All mechanics declared in presence.json and proven by cycle test.
