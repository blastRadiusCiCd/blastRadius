# agents-panel — AGENTS data feed for the ymfm NodeWatch dashboard

Generates the per-agent thread/capacity snapshot NodeWatch renders as its
third section, and pushes it to the laptop.

## Invoke

```
python3 ~/workspace/toolshop/agents-panel/agents_panel.py   # generate + push + verify
python3 ~/workspace/toolshop/agents-panel/battery.py        # regenerate, then check everything
```

Output: `~/workspace/agent-system-notes/imperatives/agents.json`, pushed to
ymfm `/mnt/c/Users/cesco/bus/agents.json` via the SSH door
(`fleet/ymfm/ymfm-ssh.sh`, base64 payload), verified by sha256 read-back.
Refresh = re-run after any register sync / agent-report refresh / weights
update, or on a loop cadence. This tool registers no schedule itself.

## Record shape

```json
{"generated_at": "2026-11-28T16:40:00-06:00",
 "rows": [{"name": "Rex", "kind": "seat", "free": null, "live": 1,
           "cap_pct": 42.1, "done_hr": 3, "state": "WORKING",
           "tasks": 14}, ...]}
```

Rows come in two groups: seat rows first (`"kind": "seat"`), then a
resource row group (`"kind": "resource"`) — UBUNTU, QWEN, LLAMA, EMBED,
GITHUB (see Per-resource rules). Every row carries `kind`. Row order is
the fixed roster order — the tasks leaderboard never re-sorts it.

Brief render columns for NodeWatch: `AGENT · FREE · LIVE · CAP% · DONE/HR · STATE · TASKS`.

## Field definitions

| field | meaning | source |
|---|---|---|
| name | seat name (data row, not a byline) | fixed roster order |
| free | threads available right now (concurrency cap − live) | per-seat rules below |
| live | threads working right now | per-seat rules below |
| cap_pct | % of the seat's capacity/budget period used | AGENT-REPORT.json `used_pct`, numeric only |
| done_hr | threads cleared in the last 60 minutes | per-seat rules below |
| state | board state | ASSIGNMENT-BOARD.json (WORKING / ASSIGNED-QUEUED / BLOCKED / CLOSED) |
| tasks | all-time tasks executed | per-row log source — see next section |

## Tasks executed (all-time) — counting sources and seed provenance

Robb's rule (2026-11-28 17:42/17:43 CST): every seat's and resource's
executions are logged somewhere, so `tasks` is always a real integer
sourced from that log — never null, never an estimate, and zero is a
real number. The leaderboard is unbalanced across seats (sources
differ) and Robb wants it anyway.

Counters persist in `state.json` under `tasks` (`counts`, source
high-water `marks`, `rex_seen`, `bus_counted`, per-row `sources`).
They were seeded once from the verified 2026-11-28 records below and
increment from the same event sources that feed `done_hr`: mark-based
seats add the delta of their log's total; Rex adds each newly returned
ARCH id; the ymfm rows add each bus record past the harvest cutoff
whose id is not yet in `bus_counted`. Re-running over the same records
never double-counts (battery-proven). If the bus door probe fails, the
bus counters keep their last real values rather than guessing.

| row | seed | seed provenance (2026-11-28) | increments from |
|---|---|---|---|
| Phoenix | 8 | motion-ledger `TOOL_COMMITTED` rows, counted 17:41 CST | new `TOOL_COMMITTED` rows in `agent-system-notes/spine/motion-ledger.tsv` (the spine's committed-work record; its items reconcile with pool-queue-log completion lines) |
| Rex | 14 | distinct ARCHes with return artifacts in the pen OUTPUT listing verified 17:31 CST (072, 075, 076, 078–084, 101, 103, 104, 105) | new ARCH ids holding a `*-RESULT*` / `*-RETURN-BUNDLE*` item in pen OUTPUT (CLASSIFIED sidecars are not returns) |
| Grok | 5 | the five completed reviews of 2026-11-28: graph dispatch review, faster-route, scope-lock, done-audit, pen-router verdict (saved replies under `agent-system-notes/`) | rows appended to `grok-seat/spend-ledger.tsv` (one row per completed call; mark = 80 rows at seed) |
| Groq | 9 | all-time `OK` completions in `~/workspace/courier/courier.log`, counted 17:41 CST | new `OK` lines for FOR-GROQ__ checker packets in the courier dispatch log |
| Cami | 57 | all-time `OK` completions in `~/workspace/courier/courier.log`, counted 17:41 CST | new `OK` lines for FOR-CAMI__ checker packets in the courier dispatch log |
| Nova | 0 | no return filings attributable to Nova exist in pen OUTPUT — 0 from that source, not a missing value | new Nova-attributable filings appearing in pen OUTPUT |
| Logan | 0 | his per-item meter landed 2026-11-28 17:32 (LOGAN-BURST-T1) and its ledger holds no items — he has executed no metered tasks. (He historically did unmetered work, which is exactly why he was blocked; unmetered work is not countable and is not back-filled.) | rows appended to `toolshop/logan-meter/usage-ledger.jsonl` |
| UBUNTU | 42 | bus packages in the harvest verified 17:25 CST | every completed package folder appearing in `C:\Users\cesco\bus\outbox` after the 17:25 cutoff (claim-loop dispositions — every node execution runs under it) |
| LLAMA | 13 | harvest result records naming `llama3.2:3b` | outbox `result.json` records naming `llama3.2:3b` after the cutoff |
| EMBED | 11 | harvest result records naming `nomic-embed-text` | outbox `result.json` records naming `nomic-embed-text` after the cutoff |
| QWEN | 0 | no production bus result names `qwen2.5:7b-instruct` yet — its work so far was eval-side; zero is the honest logged count | outbox `result.json` records naming `qwen2.5:7b-instruct` after the cutoff |
| GITHUB | 0 | no workflows exist on the blastRadiusCiCd account, so its Actions run history logs 0 runs (same source names its done_hr = 0) | — (no phone-side observable increments until a workflow exists) |

Because the FEED2 stream kept running after the 17:25 harvest, the
first seeded run already accrued the post-harvest records on top of
the bus seeds (UBUNTU 101, LLAMA 25, EMBED 58 at first ship) — that is
the counters working live, not a seed error.

CLOSED seats (TOM, DeepSeek, Copilot, Claude stand-in) and the REMOVED
seat are omitted entirely.

## Per-seat rules

- **Phoenix** — live = standing loops enabled in their cron definition
  files (phoenix-lex-loop, blast-radius-keep-working); free = null;
  done_hr = motion-ledger rows in the last 60 min.
- **Rex** — live = 1 if the newest pen OUTPUT `INTAKE-ALIVE` item is
  < 10 min old, else 0; free = null (work-side threads are not
  observable phone-side); done_hr = pen OUTPUT items named RESULT /
  CLASSIFIED / DEFECT modified in the last 60 min.
- **Grok** — concurrency cap 1 (serial API calls); live = 1 only if the
  spend ledger was appended within the last 2 min; done_hr = ledger row
  delta against timestamped snapshots (seeded from the AGENT-REPORT live
  probe, then `state.json` beside this README) over a window fully
  inside the last 60 min — the ledger itself carries dates only.
- **Groq / Cami** — concurrency cap 1 each (courier is serial per seat);
  live = 1 only while a courier process is actually running on this
  machine, else 0 with free = 1; done_hr = `OK` completions per seat in
  courier.log in the last 60 min.
- **Nova / Logan** — free = 0, live = 0, done_hr = 0; state from
  the board (ASSIGNED-QUEUED / BLOCKED). Nothing is routed to them, so
  zero is the measured truth, not a placeholder. Their `tasks` counts
  come from their own logs (see the tasks section): Nova's pen OUTPUT
  return filings (none on record → 0) and Logan's meter ledger
  (no metered items yet → 0).

## Per-resource rules

Resource rows carry cap_pct = null throughout — resources have no
budget period. Their `done_hr` and `tasks` are real integers from the
node logs: `done_hr` counts trailing-hour bus dispositions from the
same outbox records that feed `tasks` (UBUNTU = all dispositions,
QWEN / LLAMA / EMBED by the record's model field; QWEN reads 0 until
SUM7B feed packages naming qwen complete, then counts live). GITHUB's
done_hr source is the account's GitHub Actions run history — no
workflows exist, so it logs 0 completions in any trailing hour.

**The one evidence rule for the ymfm tasks counts (auditable):**
`tasks = seed + each completed package folder in the bus outbox whose
disposition time is after the 2026-11-28 17:25 CST harvest cutoff,
counted exactly once by package id`. The outbox holds only completed
packages — in-flight work sits in `doing/`, failures in `dead/` — so
no counted record is a non-completion, and the counted-id set in
`state.json` (`tasks.bus_counted`) makes every increment auditable
and recount-proof. The shipped UBUNTU 103 at 17:46 CST is exactly
42 (harvest seed) + 61 post-cutoff package ids; it is deliberately
*not* the raw outbox tally (104 folders at that moment, 43 of them
pre-cutoff baseline folders the seed already stands for).

- **UBUNTU** — the ymfm WSL instance. Probed through the SSH door
  (`echo up`): door answering + WSL responding = state WORKING,
  live = 1; unreachable = BLOCKED, live = 0. free = null.
- **QWEN** (qwen2.5:7b-instruct) / **LLAMA** (llama3.2:3b) / **EMBED**
  (nomic-embed-text) — probed through the door with `ollama list`
  (installed) and `ollama ps` (loaded). State WORKING if installed.
  One heavy model loads at a time on ymfm, so loading is exclusive:
  live = 1 for the currently loaded model, free = 1 for an installed
  model that is not loaded, free = 0 otherwise. If ollama itself is
  unreachable, all three read BLOCKED. (No GPU row: ymfm has no
  discrete GPU; the models run on CPU.)
- **GITHUB** (blastRadiusCiCd) — live state only when the `gh` CLI is
  present and authenticated as the account (`gh api user`). The CLI
  on this machine is installed but not authenticated, so the row
  falls back to the recorded state — account created 2026-11-27,
  Actions available, no workflow yet — and reads ASSIGNED-QUEUED with
  free = 0, live = 0.

## Honesty rules (null renders as —)

- `cap_pct` is null whenever AGENT-REPORT carries no numeric `used_pct`
  (UNMETERED / UNCAPPED / UNKNOWN seats: Groq, Cami, Nova, Logan).
  A percentage is never invented.
- `free` is null for Phoenix (no thread cap on record) and Rex (threads
  not observable phone-side).
- No field is ever back-filled from a stale source: a missing heartbeat
  reads as live = 0, a missing snapshot window reads as done_hr = 0.
- `tasks` is never null and never estimated: every row's count comes
  from its named log source in `state.json` (`tasks.sources`), and a
  source with no records yet reads as the real number 0.
