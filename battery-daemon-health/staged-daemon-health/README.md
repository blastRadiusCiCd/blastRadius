# daemon-health -- log-derived daemon health (2026-12-03)

daemon_health.py runs inside the guardian 300s cycle (guardian.sh
cycle()). Per core daemon it derives health FROM THE LOGS:
freshness (cadence-marker age), error patterns (PermissionError /
Traceback / Permission denied / non-Shape-A bursts in new lines),
restart churn (systemd NRestarts delta; start-marker repeats).
Process ActiveState is a cross-check only.

healthy->broken: one Shape A alert line in daemon-health.log + one
change manifest in manifests/ for the maintenance actor (Robb,
2026-12-03 01:06: the check never pages; paging is the maintenance
actors escalation, one per episode, with diagnosis attached).
broken->healthy: one Shape A recovery line. No change: silence.

State: state.json (per-log offsets + per-daemon verdict), flock via
.daemon-health.lock. No cron.

Coverage notes: dispatcher (continuity cadence 300s, stale >600s),
journalist (poll, >300s), graph-writer (watch log, >300s), session-feed
(cycle, >300s) carry freshness. drive-worker and flare CANNOT:
drive-workers log is arrival-driven (healthy gaps to ~43h) and
flares --watch loop is silent while idle -- both are covered by
error-scan + churn + process cross-check only.

Fixture replay of the 2026-12-03 dispatcher break lives in
fixture-20261203/ (daemon.log + continuity_monitor.log slices
06:40-06:58:29Z, fixture.json, manifests/, daemon-health.log).
