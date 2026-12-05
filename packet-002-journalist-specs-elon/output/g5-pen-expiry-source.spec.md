# JV04-G5: Pen Expiry Source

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
