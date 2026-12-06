# maintenance-fix-2-missing-trigger-branch

Adds the missing_trigger branch to Episode.run() (modeled on launch_env_repair) so a wire manifest executes the GRT-013 repair handler via do_repair -> verify -> close instead of closing as a build-item. The battery case drives the full run() path.

It replaces the repeated pass shape that produced non-materializable build results or failed to make all three battery must-cases green.

The entry script (main.py) constructs a test wire manifest, invokes Episode.run(), and records the execution path in a log. It is stdlib-only. `battery.py` exercises the real behaviour.
