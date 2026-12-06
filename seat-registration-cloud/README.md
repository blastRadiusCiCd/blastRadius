# seat-registration-cloud

Renders the helpers and burst rows that register the actor with the routing index using the embedded record, carrying the helper path, default model, API invocation descriptor, and all lane constraints for the overflow short check lane. Validation refuses any record using the deprecated model and ensures no credential material appears.

It replaces the repeated pass shape.

The entry script (main.py) validates the record, renders the rows on default invocation, and supports idempotent --apply to a supplied index. It is stdlib-only. `battery.py` exercises the real behaviour.
