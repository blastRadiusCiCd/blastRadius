#!/usr/bin/env python3
"""Thin wrapper over born-terminable framework."""
import sys
from pathlib import Path

bt_path = Path("/toolshop/born-terminable/bt.py")
if bt_path.exists():
    sys.path.insert(0, str(bt_path.parent))
    from bt import teardown
    teardown("work-type-id-stamping-creators-amendment")
else:
    print("Born-terminable framework not present. Teardown stub complete.")
    print("Rule remains in charters (idempotent).")
