# Warp Sentinel

The enforcement mechanism for the warp doctrine (AGENTS.md: WARP DOCTRINE,
WARP ENFORCEMENT, WARP IS DISTRIBUTED). Doctrine is not a mechanism, so this
tool is: on a fixed 30-minute cadence (cron `warp-sentinel`) it measures
every station from that station's own logs, judges it against **its own safe
max**, acts first where a bounded actuation exists, and logs every
idle-while-waiting window as a defect. Robb noticing idle capacity is
itself the failure this tool exists to prevent.

## Per-station safe parameters

"Warp" means the fastest rate inside the station's own bounds, never past
them. Each verdict below is computed against these parameters:

- **ymfm (laptop node)** — safe max is **gate v2's thermal/RAM envelope**.
  The gate itself defines the max: it admits work while the chip and
  memory are inside the envelope and defers (thermal hysteresis, RAM
  floor) when they are not. The sentinel measures demanded-slot
  utilization *under the gate* over a trailing 60 minutes: packages
  completed, gate deferral share, and idle samples (queue depth > 0, no
  heavy slot busy, no admission). A window dominated by thermal
  deferrals is the station working **at** its safe max, not idling — it is
  judged WORKING with the gate-bound reason named. The sentinel never
  touches the gate, the claim loop, or the thresholds.
- **FLARE (Cloudflare worker)** — safe max is the **platform rate limits
  and the 256 KB request bound**. The sentinel measures production
  (`source: "prod"`) jobs in the trailing 24 h from the worker's own
  call log. Zero prod traffic while node pipelines are active means
  routable transform work is bypassing the station: IDLE-WHILE-WAITING.
  No standalone actuation exists — a caller has to be wired to route
  work through it — so this station is log + report.
- **Pen (work-side queue)** — safe max is **Robb's presence and budget**:
  the drain runs only when Robb is at the work laptop (an attended Rex
  session or the staged runner, both Robb-gated). This station is
  **REPORT-ONLY** by design. The sentinel counts Drive pen INPUT
  packages with no RESULT/RETURN/NOTE in OUTPUT, excluding the held set
  (ARCH-000107..111, ARCH-000114) and items already disposed in session;
  waiting > 0 with no returns in the trailing 3 h is IDLE-WHILE-WAITING
  and is surfaced as an alarm state, never treated as a passive backlog.
- **grok (architecture/oversight)** — safe max is a **hard monthly
  budget cap of 100 USD, paced by projection**: spend hard toward the
  cap, never past it (projected month-end <= cap). An idle grok with
  reviewable work waiting is the same defect as any idle station — and so
  is a spend pace far below the projection needed to reach the cap
  while oversight work waits; the sentinel treats both as his idle
  condition. The sentinel measures artifact cadence under
  `agent-system-notes/audits/` (grok-* verdicts and raw outputs) and his
  CAP% from the dashboards' agents data when readable. **REPORT-ONLY.**
- **Groq (first-pass checker)** — safe max is the **provider rate
  limits and the courier cadence**. Measured from groq-* artifacts in
  the audits folder and courier packets awaiting his result.
  **REPORT-ONLY.**
- **cami (verifier)** — safe max is the **provider rate limits and the
  courier cadence**. Measured from cami-* artifacts and RESULT__ files
  in Drive COURIER OUTBOX. **REPORT-ONLY.**

  For all three API/checker stations, "work waiting" is mechanical, never
  assumed: unexecuted audit-loop rounds (round findings on file while
  the test registry is still unseeded) and courier packets with no
  matching result. Waiting + no station activity in the trailing 6 h is
  IDLE-WHILE-WAITING; dispatch to these stations belongs to the wiring
  design, not the sentinel.

## Actuation (bounded, act-first)

One bounded actuation exists: when ymfm is IDLE-WHILE-WAITING *because
the inbox starved* (inbox below the configured feed target while the
staged corpus still has chunks), the sentinel runs the same feed top-up
the `ymfm-node-feed` cron runs — `python3 ~/bus-tools/feed-pool.py
--topup 25` through the SSH door — restoring the configured target. It
never invents a target, never exceeds the configured one, and a
concurrent maximization effort owns any redesign of the feed itself.

## The sentinel log is the shared reminder surface

Defects and actuations are appended to
`~/workspace/agent-system-notes/warp-sentinel-log.md`. That log is the
shared surface the **audit loop and the checker stations read**: warp is
distributed, so the reminder does not live in one tool's memory. The
checker/reviewer charters carry the matching standing clause — any station
whose material shows a resource idle while its work waits names it as a
WARP FLAG — and this log is where those flags and the sentinel's own
findings accumulate for the loop to close.

## Running it

```
python3 ~/workspace/toolshop/warp-sentinel/warp_sentinel.py
```

Prints a compact per-station verdict table and a final
`SENTINEL_RESULT: QUIET|ALERT` line; exits 0 always (a failed station read
is an UNKNOWN verdict, not a crash). Paths and knobs are overridable via
`WS_*` environment variables (see the module docstring) — the battery in
`battery/` uses them to run the real script against fixture signals.
