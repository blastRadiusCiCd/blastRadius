
# Trigger Order List Fix

Adds explicit top-level "order" key to triggers.json. trigger_watcher.py now honors it via ordered_tool_names().

Order semantics (first in list order, then unlisted sorted after; unknown/duplicate entries tolerated; missing order key = sorted fallback). Pipeline family a->b->c->d relative order is preserved. All existing tables without the key continue to behave exactly as production.

Battery cases (all must pass on real main.py subprocess):
- order-honored-non-alpha
- pipeline-abcd-preserved
- no-order-fallback-sorted
- partial-order-unlisted-sorted-after
- unknown-duplicate-order-tolerated
- production-table-order-valid
- backoff-preserved (G-19 timeout/backoff logic unchanged)
