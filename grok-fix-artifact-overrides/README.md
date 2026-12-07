# grok-fix-artifact-overrides

Extends candidate template generation to support per-tool artifact overrides. The base set of tool-tree, registry-entry and home-projection is always emitted in order. Overrides replace matching ids in place or append new artifacts. Every artifact is validated against live engine enums before writing.

It replaces the repeated pass shape.

The entry script (main.py) locates the born-terminable engine via path ascent, merges overrides, validates and writes presence-artifacts.json. It is stdlib-only. `battery.py` exercises the real behaviour.
