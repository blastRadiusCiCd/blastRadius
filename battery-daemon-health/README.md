# battery-daemon-health

Rebuilt tsb-g14dr2 battery per exact exemplar schema and DEFECT fixes.

- Uses canonical presence.json schema with three artifacts exactly as specified.
- main.py performs explicit staging from ymfm, writes staging manifest, uses copytree into TemporaryDirectory sandbox, prints sandbox: line, runs real daemon_health.py with required fixture/now args, verifies BROKEN dispatcher output, exits 0 only on clean rc0.
- battery.py derives and actually tests all 7 required cases (entry_present checks main.py, sandbox_isolation parses real run output + greps copytree, hygiene_compliant does ast.parse on imports + concrete write check limited to staged manifest).
- No banned patterns, no stubs, no Path.home/expanduser, no literal triggers, no missing-tool pass strings.
- Delivering agent supplies the real bt.py/teardown.py/rebuild.py and canonical daemon-health tree.
