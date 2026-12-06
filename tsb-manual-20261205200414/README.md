# tsb-manual-20261205200414

Processes boot-camp rejection reports from the feeder for manual-rework candidates in the backlog and produces a resolution record that registers the corrected tool for promotion by the consumer. It replaces repeated manual rework passes for boot-camp-rejected candidates.

The entry script (main.py) consumes a rejection report JSON and writes a resolution record to the workspace when invoked. It is stdlib-only. `battery.py` exercises the real behaviour.
