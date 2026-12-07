# tsb-756e26b6

The tool consumes rejection events from the feeder and generates a complete born-terminable tool tree for the rejected candidate. It replaces repeated manual rework passes for boot camp rejections.

The entry script (main.py) processes a rejection identifier and records a structured rework report in the workspace. It is stdlib-only. `battery.py` exercises the real behaviour.
