# pbi-keep-242

This tool replaces the repeated manual tsb-manual-20261204170000-242 passes ("Data dictionary vs PBIX metadata comparison assert").

It implements the complete specification from JEWEL-SPEC-242.md as a born-terminable, deterministic, stdlib-only tool. It consumes a data dictionary, a PBIX metadata extraction (produced by existing read-only tooling), and the 241 property graph, then asserts bidirectional fidelity and accounts for every item in the PBIX.

The tool is promoted to the phone and integrated into the PenCircuitCore workflow. All teardown and rebuild behaviour is declared in presence.json and proven by the born-terminable cycle test.

**Invocation** (as declared in manifest.json):
```bash
python3 pbi-keep-242.py \
  --dict ./dictionary.json \
  --pbix-meta ./pbix_metadata.json \
  --graph241 ./report-graph-241.json
```

Exit code 0 = clean match. Non-zero = mismatches or undeclared items present. Report JSON and structured log line are always produced.
