# seat-registration-zara

Renders the helpers and burst rows for the registered actor from the embedded record. The rows carry the helper path, default model, command template and all lane constraints (serial_only, serial_group, max_concurrent, free_models_only, on_429, parallel). The tool validates the record and supports idempotent application to a routing index.

It replaces the repeated pass shape.

The entry script (main.py) validates the record, prints the rendered rows by default, and implements --apply with per-row conflict detection. It is stdlib-only. `battery.py` exercises the real behaviour.
