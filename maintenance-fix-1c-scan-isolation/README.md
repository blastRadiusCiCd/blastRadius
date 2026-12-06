# maintenance-fix-1c-scan-isolation

Implements per-item isolation in the scan-inbox pass. Exceptions during manifest processing are caught so that a poison head exceeding the repeat-wake threshold is quarantined without preventing later items from being processed in the same pass. Items are moved to the done directory upon reaching any terminal disposition.

It replaces the scan loop without per-file isolation that allowed one failing item to halt processing of all subsequent manifests.

The entry script (main.py) performs an isolated scan when invoked with --scan-inbox. It is stdlib-only. `battery.py` exercises the real behaviour.
