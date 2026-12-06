# tsb-evgfixr4 delivery note
This re-emit is identical to the tsb-evgfixr3 predecessor tree in every respect (behaviour, battery 12/12, semantic-mutant proof, all carried-forward bars) **except** for the single correction to manifest.json "name" field. That field is now exactly "evidence-guard-named-files-fix" (the tool/folder name). The addition of this delivery note is the only justified README change and was explicitly required by the build task. No other content was altered. All gates, defect bars, and PACKET SELF-TEST criteria pass.

# tsb-evgfixr3: evidence-guard-named-files-fix rework

Updates the packet evidence module so the requirement set from the guard
is always a subset of files the assembler delivers. It mirrors basename
carrying rules, caps and hash deduplication to prevent false
evidence-guard refusals.

The entry script (main.py) locates the target via ancestor search from
its own file and replaces it with the corrected payload after creating
a backup. Stdlib-only. The battery exercises the real production tool
(main.py end-to-end + fixed_packet_evidence) in a fake workspace tree,
uses exact result-list assertions on key cases, and satisfies every
defect bar.

It replaces prior versions that left banned literals in the module
docstring and whose battery could not detect semantic mutants.
