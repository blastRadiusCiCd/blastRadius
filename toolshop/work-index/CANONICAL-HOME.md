# work-index writer — CANONICAL HOME: ymfm (2026-12-07 hardening)

The canonical copy of `work_index.py` + `battery.py` lives on ymfm:
`ymfm:~/workspace/toolshop/work-index/` (Robb's order 2026-12-07:
"writing everything to YMFM that we can").

This phone-side copy is a PULLED CHECKOUT:
- Do not edit it independently. Edit on ymfm first, then pull the
  file down through the SSH door and verify md5 equality.
- The index DATA sync is separate and unchanged: the writer's own
  `sync` command append-merges `work-index.acl` with the ymfm
  canonical copy both ways.

State at the 2026-12-07 tranche (evidence:
agent-system-notes/toolshop/YMFM-HARDENING-2026-12-07.md):
- work_index.py md5 a1bbca16a910003c948ef53ae0a27baf (both sides)
- battery.py    md5 385dcaa68c04fc5afa870544791a50ac (both sides)
- ymfm writer validates canonical index: 131 entries, 0 problems;
  battery PASS on ymfm; carries the `requirement` field
  (REQ-[0-9]{4}, added 2026-12-07, Cami PASS/PASS).
- The stale pre-tranche ymfm copy is preserved on ymfm as
  work_index.py.bak-20261207-precanonical (md5 f44993a2...).

Hygiene reconciliation (2026-12-07, post-wave-1; evidence:
agent-system-notes/toolshop/PBI-WAVE1-EXECUTION-2026-12-07.md
hygiene addendum, Cami PASS/PASS):
- Wave-1 battery additions had landed phone-side only. The
  phone battery.py was a strict superset of the ymfm copy
  (217 lines added, 0 removed); it was pushed to ymfm and is
  now canonical there too — battery.py md5
  030235053ecb06fed988e5a2c21dcb21 on BOTH sides (pre-push
  canonical preserved on ymfm as
  battery.py.bak-20261207-hygiene-prepush).
- The battery's sibling modules oneshot_metrics.py and
  pbi_feed.py (absent on ymfm) were pushed with it — md5
  parity both sides: pbi_feed.py 75cdf77979628be60f91c45593288ed5,
  oneshot_metrics.py 9562a5a6de509425e7efab1176678344.
- Battery on the ymfm copy: PASS (0 failures).

Transition tranche (2026-12-07, post-wave-1; evidence:
agent-system-notes/toolshop/PBI-WRK-TRANSITION-FIX-2026-12-07.md,
Cami PASS/PASS):
- work_index.py gained transition() (field-preserving supersede)
  + the `transition` CLI; feed()'s write-back routes through it.
  pbi_feed.update_job() routes through it too.
- Edited on ymfm first, then pulled down; md5 parity both sides:
  work_index.py 2d178921897cae840b64d9b7934ceecc,
  battery.py 3690c6d8f85388aa24b84c40df7c9846,
  pbi_feed.py e884f49d0825be7272a11adb6133a1be,
  oneshot_metrics.py 9562a5a6de509425e7efab1176678344 (unchanged).
  (The pbi_feed md5 also supersedes the hygiene record above —
  the 16:25 kicker fix had already moved it on both sides.)
- Pre-change copies preserved on ymfm as
  *.bak-20261207-transition. Battery PASS on both copies.

Sync-bracketed allocation tranche (2026-12-08, WRK:00000120 /
MF-19; evidence:
agent-system-notes/toolshop/WORK-INDEX-BRACKETED-ALLOCATION-2026-12-08.md,
Cami PASS/PASS):
- work_index.py gained the sync bracket: store-path writes
  (this index of record and its checkouts/mirrors — see
  store_paths()) allocate + append on the canonical home under
  its flock (append_locked / mint_append), fold-verified before
  an id returns; door-down refuses BY NAME (AllocationDefect).
  Transitions on store paths are bracketed identically; sync
  refuses same-id-divergent pushes by name (SYNC-COLLISION).
  Local checkouts are pull mirrors for allocation purposes.
- The phone battery.py was found AHEAD of canonical again
  (the 2026-12-07 fence-completion cases, phone-side only —
  this row's own drift instance): the phone superset was
  reconciled UP to ymfm before the edit, so the canonical
  battery now carries every case.
- Edited on ymfm first, then pulled down; md5 parity both
  sides: work_index.py a74ab7fda655f36b7c3a673074e8056f,
  battery.py 90fc234177db2868961fccb7df74c616,
  pbi_feed.py eab11949574953e1973c8fdf9b36efac.
  Pre-change copies preserved on ymfm as
  *.bak-20261208-bracketedalloc. Battery PASS on both homes;
  canonical index validates 318 entries, 0 problems.

Partition tranche (2026-12-12; evidence:
agent-system-notes/toolshop/WORK-INDEX-PARTITION-2026-12-12.md,
Cami two-call check dispositioned there):
- work_index.py gained the optional `project=` field (PROJECTS
  vocabulary validated on append/validate; UNCLASSIFIED refused
  as a derived bucket; render order after work_type).
  battery.py gained the five project-field cases. Edited on
  ymfm first, then pulled down; md5 parity both sides:
  work_index.py af20a5c08daa60900a3bb2ba58901d37,
  battery.py da8c3d61ea6c461edd46eee34070ac18.
  Pre-change copies preserved on ymfm as
  *.bak-20261212-partition. Battery PASS on both homes;
  canonical index validates 424 entries, 0 problems.
- NEW canonical tooling beside the writer: work_partition.py
  (md5 240b4b336d837ae63e811b2c4679fa36) + battery_partition.py
  (md5 794b8cbd50c1ed985614cce2436b8f7c), same edit-on-ymfm /
  pull-down discipline, battery PASS on both homes. The
  derived mapping table work-project-map.acl lives beside the
  canonical index (~/workspace/indexes/system/); a mirror sits
  beside the phone checkout index for phone-side reads.

Resource-backfill tranche (2026-12-12; evidence:
agent-system-notes/toolshop/RESOURCE-BACKFILL-2026-12-12.md,
Cami two-call check dispositioned there — call 1 UNVERIFIED
with one accepted fix, call 2 VERIFIED):
- work_partition.py gained the derived resource store + the
  `derive` verb + tier-aware waves (declared / derived /
  undeclared-hard; a hard row conflicts with every other row
  of its project). Edited on ymfm first, then pulled down;
  md5 parity both sides: work_partition.py
  2c26dd833b3f3c3bfa88e539eb06fe07, battery_partition.py
  f6bc28aa9e2fc0ca9e9cc8a0032efd4d (38 cases, PASS both
  homes). Pre-change copies preserved on ymfm as
  *.bak-20261212-resbackfill.
- NEW derived store work-resource-map.acl beside the
  canonical index (md5 fb08cd117aeb7b48976ab8fe5f4f2916;
  mirror beside the phone checkout): 68 RES records,
  provenance derived-from-text, written ONLY by the derive
  verb. The canonical index itself was never written by this
  tranche; it validates 424 entries, 0 problems throughout.

Graph-home disposition tranche (2026-12-15; WRK:0000028D /
gap E5, board session 003 item A8; evidence:
agent-system-notes/toolshop/GAP-TRUTH-TESTS-R1-2026-12-15.md
test E5 + battery_e5_empty_home.py 12/12 in graph-dispatcher):
- CANONICAL GRAPH HOME, declared: the work GRAPH (distinct
  from this writer's index) has exactly one home —
  ~/workspace/agent-system-notes/backlog/work-graph.jsonl
  (Home B; 2,444 folded items at the E5 scan, live-appended).
  Every resolver already defaults there: pbi_feed
  .canonical_graph_path() by ascent, GD_GRAPH in
  graph_dispatcher.py / blocked_engine.py / dwell_capture.py.
- Home A (~/workspace/toolshop/work-index/work-graph.jsonl,
  0 bytes since 2026-12-12 23:28) is RETIRED-EMPTY: renamed in
  place to work-graph.jsonl.RETIRED-EMPTY-HOME-2026-12-15
  (exhibit preserved), pointer left at
  work-graph.HOME-POINTER.md. Reason: the E5 scan proved total
  divergence (fold A = 0, fold B = 2,444, 0 unattributed) —
  the empty file was a silent trap: any reader resolving to
  it folded an empty graph over a live system. Nothing
  foldable remains at the old path (a resolver now gets
  file-not-found, loud), and the resolvers refuse the retired
  path BY NAME: pbi_feed.canonical_graph_path() (env
  override) and resolve_graph_path() (explicit --graph), and
  the GD_GRAPH reads in graph_dispatcher.py /
  blocked_engine.py / dwell_capture.py at import.
- pbi_feed.py reconciliation in the same tranche: the phone
  copy was found AHEAD of ymfm (WRK:0000023B verified append
  + WRK:0000023C structured done criteria, phone-side only).
  Per this record's discipline the superset was reconciled UP
  to ymfm first (pre-reconcile canonical preserved on ymfm as
  pbi_feed.py.bak-20261215-e5-reconcile), the E5 guard was
  then applied, and the result pulled back down — md5
  ef755b2b7f3fd4d889b4a4d929d4b4d5 on BOTH sides.