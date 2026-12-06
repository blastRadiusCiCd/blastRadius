# maintenance-fix-4-envfill-failclosed

Applies fail-closed environment prefixing to commands. Compound commands containing shell operators are refused for routing to the evaluator; simple commands receive the prefix spliced textually.

It replaces the repeated actor fix passes for the launch environment prefix corruption defect.

The entry script (main.py) accepts a command argument (and optional --env prefix), performs operator detection, and returns either the spliced command or a refusal indicator. It is stdlib-only. `battery.py` exercises the real behaviour.
