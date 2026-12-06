# grok-fix-static-presence-enums

Generates presence-skeleton.json with enum lists synchronized from the live engine via path ascent. This keeps backlog template generation current and eliminates static enum drift.

It replaces the repeated pass shape.

The entry script (main.py) locates the engine, extracts current values and writes the skeleton into the tool tree. It is stdlib-only. `battery.py` exercises the real behaviour.
