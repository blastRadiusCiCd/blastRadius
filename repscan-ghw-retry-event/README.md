# repscan-ghw-retry-event

Deterministic replacement for the recurring `github-worker-activity` / `ghw-retry-event` shape (fingerprint `f54f511605214653`).

## Purpose

This tool eliminates the need for repeated `keeper-L2`, `keeper-L24`, and `keeper-L30` passes on this exact GitHub wire shape by providing a fast, stdlib-only, deterministic decision.

## What it replaces

- All previous manual/LLM keeper reviews of events matching:
  ```json
  {
    "kind": "github-worker-activity",
    "subject": "ghw-retry-event",
    ...
  }
  ```
  with fingerprint `f54f511605214653`.

The tool is born-terminable, has a battery test exercising real behaviour, and follows the promotion pipeline manifest contract.

