# pbi-keep-248

This tool replaces the repeated manual `tsb-manual-20261204170000-248` passes
that executed parameterized DAX unit tests with golden values across date
filters.

It is a born-terminable, deterministic implementation of JEWEL-SPEC-248
(sections 1-7). The entry point runs a complete set of test cases (simple
sum, YTD boundary, YoY, empty period, rolling-12, golden-change detection),
compares results to golden values, writes a structured report and log, and
exits cleanly only when every must case matches.

The tool tree satisfies the bt-standard (presence.json, thin teardown/rebuild
wrappers, cycle-tested battery). All artifacts are declared. The battery
asserts real behaviour and follows the exact promotion-pipeline CASE line
protocol.

**Replaces**: tsb-manual-20261204170000-248 (Power BI parameterized DAX
testing with golden values).
