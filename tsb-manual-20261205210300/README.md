# tsb-manual-20261205210300

Consumes boot camp rejection events from the backlog and produces a structured analysis with root causes and rework instructions for the consumer.

It replaces repeated manual rework passes on boot-camp-rejection patterns.

The entry script (main.py) parses the event and writes rejection-analysis.json with the classified results. It is stdlib-only. `battery.py` exercises the real behaviour.
