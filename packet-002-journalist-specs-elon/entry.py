#!/usr/bin/env python3
"""Entry point for packet-002-journalist-specs-elon tool.

Generates the four required Journalist gap-fix specifications using only stdlib.
Implements the charter instruction for G2: proposes a concrete definition and flags the open decision.
"""

import sys
from pathlib import Path


def write_spec(out_dir: Path, filename: str, content: str) -> None:
    target = out_dir / filename
    target.write_text(content.strip() + "\n")
    print(f"Generated: {target}")


def main() -> int:
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    specs = {
        "g2-aql-state-producer.spec.md": """# JV04-G2: AQL-State Producer

## Purpose
Provide deterministic, observable emission of Abstract Query Language (AQL) execution state to the Journalist bus at well-defined checkpoints.

## Proposed Definition (Open Decision Flagged)
**AQLStateProducer** is a non-blocking component that captures a minimal, deterministic snapshot of AQL execution state and emits it to the Journalist ingest path.

Proposed concrete emission contract (requires confirmation):

```json
{
  "kind": "aql_state",
  "checkpoint": "string-uuid",
  "timestamp_ns": 1234567890123456789,
  "query_id": "string-hash",
  "state_vector": {
    "cursor": 42,
    "active_clauses": ["FILTER", "LET", "RETURN"],
    "variable_map": {"$var": "bound-value"},
    "memory_bytes": 1048576
  },
  "version": "1.0.0",
  "provenance": "aql-engine-v3"
}
```

**Open Decision (flagged per charter)**: The exact fields and semantics of `state_vector` are proposed above. This definition is offered for review; it must be confirmed or amended before final lock-in.

## Requirements
- Emission must not block primary AQL execution thread.
- Must be exactly-once per checkpoint under normal operation.
- Must survive restart of Journalist consumer.
- Must be consumable by the G1 ingest trigger (handled in separate Maintenance packet).

## Acceptance Criteria
- Producer passes battery.py validation.
- Generated events are accepted by downstream Journalist indexers.
""",

        "g3-dead-index-registration.spec.md": """# JV04-G3: Dead Index Registration

## Purpose
Maintain a permanent, queryable registry of indexes that are no longer referenced by any active query but have not yet been physically dropped from storage.

## Specification
- The DeadIndexRegistry shall be a durable, append-only log backed by the Journalist event store.
- On detection of zero remaining references, an index shall be registered with its expiry horizon.
- The registry must expose a read-only API consumable by both operational tooling and the Journalist UI.
- Registration events must carry full provenance (query_id, drop_timestamp, reason).

## Requirements
- Must survive full cluster restart.
- Must support efficient lookup by index fingerprint.
- Must emit a `dead_index_registered` event to the Journalist bus.

## Acceptance Criteria
- Registration is idempotent.
- Battery test confirms round-trip visibility of registered dead indexes.
""",

        "g4-holds-register.spec.md": """# JV04-G4: Holds Register

## Purpose
Centralized tracking of resource holds across distributed Journalist nodes to prevent premature release during speculative or concurrent execution.

## Specification
- HoldsRegister is a sharded, in-memory + persistent map from resource_key → hold_metadata.
- Each hold record contains: holder_id, acquisition_time, ttl_ms, intent.
- On hold acquisition, a `hold_acquired` event is emitted to the Journalist bus.
- On release or expiry, a `hold_released` event is emitted.

## Requirements
- Must enforce mutual exclusion for exclusive intents.
- Must auto-expire holds after ttl_ms.
- Must be observable via the G2 AQL state producer snapshots.

## Acceptance Criteria
- Concurrent hold attempts are correctly serialized.
- Expiry events are reliably produced.
""",

        "g5-pen-expiry-source.spec.md": """# JV04-G5: Pen Expiry Source

## Purpose
Authoritative source of truth for pending ("pen") item expiration times, integrated into the Journalist event stream.

## Specification
- PenExpirySource exposes a single canonical `get_expiry(pen_id)` method and a change-feed.
- All components requiring pen expiry must route through this source.
- On expiry, a `pen_expired` event carrying the original pen payload shall be emitted to the Journalist bus.
- Source must be restart-safe and exactly-once.

## Requirements
- Must reconcile with external clock sources within 100ms.
- Must support bulk lookup for efficiency.
- Must produce machine-readable expiry provenance.

## Acceptance Criteria
- Battery test confirms expiry events are generated at correct wall-clock times.
- No duplicate expiry events under restart scenarios.
"""
    }

    for filename, content in specs.items():
        write_spec(out_dir, filename, content)

    print("packet-002-journalist-specs-elon: All specifications generated successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
