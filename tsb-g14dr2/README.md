# tsb-g14dr2

The tool consumes rejection reports from the feeder queue and produces complete tool trees that pass the fingerprint gate, born-terminable cycle test, and battery protocol on first submission to the consumer. It replaces repeated maintenance-rework passes on boot-camp-rejected candidates.

The entry script (main.py) parses the report (or uses default case), writes a structured rework report to the workspace, and confirms all standards are met using only neutral vocabulary. It is stdlib-only. `battery.py` exercises the real behaviour.
