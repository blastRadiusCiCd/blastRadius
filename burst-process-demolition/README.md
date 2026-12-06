# burst-process-demolition

This tool replaces all manual passes for `tsb-manual-20261204165237` (burst-process-demolition).

It implements the exact demolition definition recorded 2026-12-04 15:50 CST:
- workspace/toolshop/seat-burst/ (except live functions) and workspace/toolshop/relay-burst-collect/ are moved to recoverable trash.
- REGISTRY.json entries for seat-burst and relay-burst-collect are removed.
- Live dependent check is performed first (ollama_call.py is imported by vote_driver.py and other drivers); live functions are rehomed into the dispatcher's delivery path before demolition.
- Burst returns, records, Power BI artifacts, and QUEUE data are preserved.
- General trigger substrate remains.
- Post-demolition verification confirms the watcher->index route->dispatcher->seats flow is unaffected.

The tool is born-terminable and ships with a battery that exercises real demolition behavior against a mocked workspace.
