# bootcamp-outcome-freshness-fix

The tool verifies freshness of bootcamp outcomes using attempt-time correlation, 60s skew tolerance and newest-first ordering before accepting a REGISTRY promotion or FAILURE.md verdict for a given job.

It replaces repeated manual fix passes for bootcamp outcome freshness.

The entry script (main.py) performs the freshness check using deterministic timestamp logic (is_fresh with attempt-time correlation) and writes a report when invoked. It is stdlib-only. battery.py exercises the real behaviour including all freshness logic paths, restores the report on exit, and prints self-test evidence.
