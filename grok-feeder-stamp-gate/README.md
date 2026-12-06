# grok-feeder-stamp-gate

## Purpose
Implements the required intake gate that refuses any manifest lacking a valid stamp before it can reach Engine._process_manifest() and the downstream call.

## Stamp Contract
A manifest (JSON object) is STAMPED iff it carries BOTH:
- `order_ref`: a non-empty string (an order reference, e.g. "WRK:00000048"), AND
- `work_type_id`: a non-empty string (e.g. "idx:000000bb").
Each may appear either at the manifest top level OR inside a nested `"stamp"` object. If a `"stamp"` key is present it must be a JSON object; a stamp that is present but malformed (not an object, or either field missing / empty / not a string) is MALFORMED and refused. A manifest with neither top-level fields nor a stamp object is UNSTAMPED and refused.

## Integration Point
Insert the gate call in `Engine.run_wave()` (engine.py) after `load_manifest(f)` succeeds and BEFORE the item is appended to `items`, claimed into active, or passed to `_process_manifest`.

The caller.py hand-delivery path is out of scope and is not gated by this component.

## Usage
```bash
python3 main.py --inbox /path/to/inbox --refused /path/to/refused --log /path/to/processing.log
```
