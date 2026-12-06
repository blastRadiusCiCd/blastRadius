# maintenance-fix-5-dispatch-unification

Implements unified dispatch for maintenance episode repair keyed exclusively by sub_cause. The episode class is advisory only. Unimplemented sub-causes fail explicitly with no_repair_implemented instead of degrading silently.

It replaces the repeated pass shape for maintenance-fix-5-dispatch-unification.

The entry script (main.py) constructs representative manifests for each dispatch path and drives Episode.run() on them, recording the full actor log and final result for each into maintenance-fix-5.log at the workspace root (and to stdout). It is stdlib-only. `battery.py` exercises the real behaviour.
