# tsb-manual-20261204151440

Performs coverage validation by comparing architecture claims, maintenance grants, classifier rules, view registry, trigger registry and routing table. It files detected gaps as structured findings through the break_filer.

It replaces repeated manual gap-assessment passes.

The entry script (coverage_checker.py) loads the live stores, executes the gap checks, and invokes the break_filer for each finding. It is stdlib-only. `battery.py` exercises the real behaviour.
