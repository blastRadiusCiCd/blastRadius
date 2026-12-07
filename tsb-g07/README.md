# tsb-g07

Parses boot camp rejection reports from the promotion pipeline and generates structured rework charters for the next candidate iteration.

It replaces repeated manual maintenance rework passes on boot camp rejected candidates.

The entry script (main.py) reads a rejection report argument, extracts failure information, and writes rework-charter.json. It is stdlib-only. `battery.py` exercises the real behaviour.
