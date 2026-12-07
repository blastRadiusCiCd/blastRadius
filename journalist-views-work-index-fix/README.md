# journalist-views-work-index-fix

Applies deterministic fixes to the journalist view implementation so that status-based queries read the folded work-core index joined to the status index, the blocked status group is recognized, and the telemetry history parser accepts both poll message formats. All changes are delivered through a canonical payload and append-only index updates.

It replaces repeated manual journalist views index fixes.

The entry script (fix.py) copies the canonical payload to the target views location and appends the required index rows. It is stdlib-only. `battery.py` exercises the real behaviour.
