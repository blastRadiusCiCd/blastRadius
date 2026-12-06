# watcherfix-canary-std

This tool serves as a deterministic canary that prints a fixed success line to verify that trigger events propagate correctly through the consumer, the feeder, and the consumer.

It replaces the repeated pass shape for the watcherfix canary.

The entry script (main.py) prints exactly the line CANARY-OK watcherfix-canary-std to stdout and exits with code 0. It is stdlib-only. `battery.py` exercises the real behaviour.
