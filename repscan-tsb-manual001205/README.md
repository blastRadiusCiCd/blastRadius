# repscan-tsb-manual001205

The tool detects repetitions of the tsb-manual001205 draft pattern in the backlog and records a structured report for the consumer.

It replaces repeated manual draft passes with kind=draft subject=tsb-manual001205 fingerprint=d94425c744602e9f.

The entry script (scan.py) performs the scan and writes the report file when invoked. It is stdlib-only. `battery.py` exercises the real behaviour.
