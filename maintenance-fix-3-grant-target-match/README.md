# maintenance-fix-3-grant-target-match

The tool corrects grant selection inside the repair launch environment so that every launch-env-repair grant row is examined and the row whose target matches the manifest is chosen before predicates are evaluated. This prevents the first row from always winning.

It replaces the repeated pass shape that produced inconsistent grant selection.

The entry script (fix.py) selects the matching grant, records the choice, and writes the repair log when invoked. It is stdlib-only. `battery.py` exercises the real behaviour.
