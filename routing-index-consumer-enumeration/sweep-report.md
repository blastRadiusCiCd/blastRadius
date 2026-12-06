# Routing Index Consumer Registry

Generated: 2026-12-05

## Sweep Method
Systematic review of the function index + exhaustive grep sweeps (2026-12-04 16:33 CST seed list expanded). Keywords: ROUTES, KINDS, ROUTE, RECORD_KINDS, GRANTS, seat-order, caps, dispatcher, burst-collect, courier, grant check, coverage-checker, queue-watcher. Completeness is itself a coverage-checker class.

## Registered Consumers

* **dispatcher.py** — ROUTES, KINDS
  → Primary routing and kind decisions
* **graph-dispatcher** — ROUTE
  → Graph-based route selection
* **relay-intake-record/record_append.py** — ROUTES by kind
  → Kind-specific route selection during record append
* **the-wrench** — RECORD_KINDS, parameter index writes
  → Writes to parameter index; reads kind definitions
* **grok-feeder (manifest.py, spend.py, feeder.py)** — seat feeding, spend caps
  → Performs seat allocation and enforces spend caps
* **assignment/battery** — seat assignment tables
  → Maintains and reads seat assignment structures
* **vote_driver.py** — seat argv, pacing, serial grouping
  → Rogue consumer; scheduled for retirement in favor of dispatcher
* **seat-burst drivers** — hard-coded seat argv, pacing, serial grouping
  → Rogue consumers; scheduled for retirement
* **break_filer.py** — destination: Maintenance inbox
  → Hard-coded destination decision
* **relay-burst-collect** — hard-coded scan root, queue-intake destination
  → Hard-coded routing and destination logic
* **queue-intake** — accepts from burst-collect
  → Receives routed intake from burst-collect
* **courier** — route rows from index
  → Must read route rows from central index (no local route table)
* **Maintenance pre-repair grant check** — GRANTS
  → Decision-path consumer; reads GRANTS.json directly by design
* **coverage-checker** — reads live indexes directly
  → Self-consuming validation tool
* **queue-watcher** — routing index consumer
  → tsb-manual-20261204163215

## Consolidation Check
No live route/caps/seat-order/kind/grant/destination tables exist outside the routing index. All decision-making components are registered. Future unregistered consumers will be coverage-checker findings.
