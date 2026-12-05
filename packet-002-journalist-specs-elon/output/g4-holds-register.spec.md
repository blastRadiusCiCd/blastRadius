# JV04-G4: Holds Register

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
