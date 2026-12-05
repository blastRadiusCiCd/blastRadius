#!/usr/bin/env python3
"""Entry point for routing-index-spec-authoring.

Writes the authoritative routing index specification to routing-index-spec.md.
Strictly stdlib only.
"""

SPEC = """# Routing Index System Specification
**Version:** 2026-12-05
**Status:** Authoritative / Production Ready
**Replaces:** All prior hard-coded tables, manual dispatcher routing logic, and repeated manual spec passes (tsb-manual-20261204163914 and predecessors)

## 1. Total Routing Index

A single consolidated, machine-readable index that both the primary `dispatcher` and `graph-dispatcher` read as source of truth. Hard-coded tables are superseded.

**Schema (per route row):**
- `component_id` (string, primary key): `work-type:from:to`
- `work_type` (string): canonical work type ID (see Work Type Index)
- `from` (string): source component ID or special value (`*`, `queue`, `seat`, `graph-exit`)
- `to` (string or array): target component ID(s); may be weighted for graph-dispatcher
- `payload_ceiling` (integer, bytes): maximum payload size allowed on this route
- `seat_order` (array of strings): ordered list of seats eligible to receive this work type
- `caps` (object): per-seat caps `{ "seat-name": integer }`
- `timing` (object): `{ "reset_after_seconds": int, "cooldown_seconds": int }`
- `failover` (object): Charter Amendment 1 failover rules (see section 7)
- `queue_watcher` (boolean): true if this row is monitored by the queue watcher (tsb-manual-20261204163215)

Both dispatchers load this index at startup and on SIGHUP. Route selection is performed by exact `component_id` match or wildcard fallback.

## 2. Work Type Index

Every work type is assigned a permanent, canonical string ID. These IDs are used for stamping, routing, journaling, and payload carriage.

**Canonical Work Types:**

| ID                    | Description                              | Category              | Payload Carries ID |
|-----------------------|------------------------------------------|-----------------------|--------------------|
| `dispatch`            | Primary dispatcher routing decision      | routing               | Yes                |
| `graph-dispatch`      | Graph-based routing                      | routing               | Yes                |
| `record-append`       | Append-only record mutation              | data                  | Yes                |
| `voting`              | Voting / ratification cycle              | decision              | Yes                |
| `spec-writing`        | Specification authoring                  | authoring             | Yes                |
| `burst-ideation`      | High-volume ideation sessions            | creative              | Yes                |
| `ratification`        | Formal evaluation and ratification       | decision              | Yes                |
| `mining`              | Knowledge / pattern mining               | analysis              | Yes                |
| `maintenance`         | System maintenance and repair            | operations            | Yes                |
| `packaging`           | Packaging and promotion                  | delivery              | Yes                |
| `screen-execution`    | Screen / UI execution                    | execution             | Yes                |
| `demolition`          | Safe decommissioning of components       | operations            | Yes                |

All new work types **must** be added to this index before use. The index is the single source of truth for `the-wrench RECORD_KINDS`, dispatcher `KINDS`, and record-append kind mappings.

Work-type-ID is **stamped** on every payload (tsb-manual-20261204161857, ...161907, ...162251) and carried through the entire lifecycle.

## 3. Function Index + Helper Table

Modeled on `Maintenance/GRANTS.json` (deny-by-default).

**Functions:**

- `route` – Perform routing decision
- `author-spec` – Author or amend specifications
- `vote` – Cast or tally votes
- `ideate` – Participate in burst ideation
- `ratify` – Perform formal ratification
- `mine` – Execute mining operations
- `maintain` – Perform maintenance/repair
- `package` – Package and promote artifacts
- `execute-screen` – Execute screen-based work
- `demolish` – Execute demolition
- `journalist-read` – Read actor-facing journalist view

**Helper Table (function → allowed actor IDs):**

```json
{
  "route": ["dispatcher", "graph-dispatcher", "phoenix"],
  "author-spec": ["grok", "jewel", "cami"],
  "vote": ["elon", "frame", "jewel", "phoenix"],
  "ideate": ["*"],
  "ratify": ["phoenix", "cami"],
  "mine": ["grok", "mining-seat"],
  "maintain": ["phoenix", "maintenance-seat"],
  "package": ["packaging-seat"],
  "execute-screen": ["screen-seat"],
  "demolish": ["demolition-seat"],
  "journalist-read": ["*"]
}
```

Default policy is **deny**. Explicit allow list only.

## 4. Rules Index

**Schema:**
- `rule_id` (string, primary key)
- `text` (string): human and machine readable rule
- `applies_to` (object): `{ "function": [...], "actor": [...], "work_type": [...] }`

**Example Rules:**

- `rule-001`: "All spec-writing must be routed through the deterministic authoring tool when available."
- `rule-002`: "Payloads exceeding the route's payload_ceiling must be rejected with typed error."
- `rule-003`: "Voting work types may not use fallback routing (no-fallback exclusion tsb-manual-20261204163103)."
- `rule-004`: "Actor-ID journalist view is read-only and visibility-filtered."

Charters contain **only pointers** to rule_ids. Enforcement layer reads the Rules Index directly. One-parameter actor view (`rules?actor=ID`) returns the filtered, applicable rule set for that actor.

## 5. Actor-ID Journalist View

Single view, single parameter (`actor_id`). Returns only information the actor is permitted to see. Decision paths remain direct (no indirection through this view for core routing logic). Used for actor-facing dashboards, rule visibility, and seat-order awareness.

## 6. Integration Requirements

- Work-type-ID stamping and payload carriage **must** use IDs from section 2.
- Queue-watcher route rows (tsb-manual-20261204163215) are marked with `queue_watcher: true` in the Total Routing Index.
- Charter Amendment 1 failover logic is embedded in the Total Routing Index `failover` field.
- Both dispatchers **must** load and validate the index on every reload.

## 7. Charter Amendment 1 – Failover

If primary routing target is unavailable:
1. Use `failover.targets` ordered list.
2. Respect per-route `failover.max_hops` and `failover.timeout_ms`.
3. Log failover event with original `component_id`.

## 8. Validation & Enforcement

- `battery.py` in this tool validates that all defined work types appear in the routing index.
- Runtime enforcement reads indexes directly (no cached copies except for hot-path performance with invalidation).
- Any component introducing a new work type or function **must** update this specification and the indexes before deployment.

**This document is the canonical specification.** All implementations must conform. Changes require a new version of this spec.
"""

import sys
from pathlib import Path

def main() -> None:
    out_path = Path("routing-index-spec.md")
    out_path.write_text(SPEC, encoding="utf-8")
    print(f"Successfully authored {out_path}")
    sys.exit(0)

if __name__ == "__main__":
    main()
