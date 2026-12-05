# JV04-G2: AQL-State Producer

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
