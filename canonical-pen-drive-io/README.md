# canonical-pen-drive-io

Canonical Pen/Drive I/O per INDEX LOOP cycle1 IL-07 (ratified 3/3).

All reads and writes to Pen or Drive storage MUST go through the
`drive_worker_client` function (or its CLI wrapper) provided by this
tool. A single retry/auth-failure policy is applied; zero bypasses
are permitted.

**Replaces**

- Every occurrence of the repeated pattern `kind=None subject=None fingerprint=None`
- All ad-hoc `open()`, `Path.read_text()`, `Path.write_text()`, and equivalent
  calls that targeted pen/drive locations
- Inconsistent retry and error-handling logic scattered across the codebase

**Usage**

```python
from toolshop.intake.canonical_pen_drive_io.drive_worker_client import drive_worker_client
content = drive_worker_client("read", "/pen/path/file.txt")
drive_worker_client("write", "/pen/path/output.txt", "payload")
```

Every operation is recorded in the canonical audit log at `~/pen-drive-io.log`.

See `manifest.json` for the formal contract and `battery.py` for live behaviour assertions.
