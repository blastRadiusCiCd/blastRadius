# work-type-registration-env-repair

The tool registers the launch-environment repair work type by emitting a deterministic seed artifact for the work type index. It ensures registration succeeds independent of launch environment layout or configuration defects.

It replaces the repeated work type registration pass shape.

The entry script (register.py) writes the seed JSON file when invoked. It is stdlib-only. `battery.py` exercises the real behaviour.
