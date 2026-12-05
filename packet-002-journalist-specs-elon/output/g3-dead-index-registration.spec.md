# JV04-G3: Dead Index Registration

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
