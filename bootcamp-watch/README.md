
# bootcamp-watch

Deterministic watcher that surfaces boot camp gate rejections to the Maintenance team via the standard watcher → break-filer route.

## What this tool replaces

It fully replaces the recurring manual passes with the exact shape:

```
kind=watch-tool
subject=boot camp rejection watch
fingerprint=None
```

These passes existed because the backlog tool records boot camp rejections but never filed a break, and no automated watch covered the boot camp gate. The two Dec 3 fingerprint rejections and the 15 parked backlog jobs were invisible to producers.

Companion work BRK-20261205T061522Z-toolshop-bootcamp adds the Maintenance classifier rule and grant so breaks filed by this tool are actioned.

## Files

- `manifest.json` — promotion metadata
- `bootcamp_watch.py` — production entry point (stdlib only)
- `presence.json`, `teardown.py`, `rebuild.py` — born-terminable compliance wrappers
- `battery.py` — live behavioural test exercising real backlog queries and break filing
- `README.md` — this file

The tool is now part of the canonical intake tree under `toolshop/intake/bootcamp-watch/`.
