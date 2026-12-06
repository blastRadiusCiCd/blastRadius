# Watcher Timeout Backoff Fix

Adds per-tool backoff record to watcher state to prevent repeated full-timeout burns on hung tools.

State record (top-level "timeouts" dict in watcher-state.json):
{
  "tool-name": {
    "last_timeout": "ISO-string",
    "last_timeout_epoch": float,
    "backoff_until": "ISO-string",
    "backoff_until_epoch": float,
    "consecutive_timeouts": int,
    "timeout_seconds": int
  }
}

At top of each tool iteration: if backoff active, log skip_backoff event and skip (no evaluate, no run, baselines untouched). Timeout refreshes record (backoff_window = backoff_seconds if positive int else 2*timeout_seconds). Successful non-timeout run clears entry. Timeout never advances baselines.

Battery cases (all must pass in sandboxed HOME against real main.py):
- timeout-records-backoff
- second-pass-skips-in-backoff
- backoff-expiry-retries
- success-clears-backoff
- no-backoff-no-regression
