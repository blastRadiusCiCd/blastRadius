# seat-registration-jensen

Renders the routing index rows for the registered actor from the embedded record and applies them idempotently to an index file while enforcing lane constraints, perishable-model guards, and credential exclusion. The battery validates row content, conflict refusal, and all must-cases.

It replaces the repeated pass shape that produced build result not materializable due to no manifest.json section.

The entry script (main.py) validates the record, renders the two rows or appends them when --apply --index is used. It is stdlib-only. `battery.py` exercises the real behaviour.
