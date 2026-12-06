
#!/usr/bin/env python3
"""Thin CLI delegating to the included patched trigger_watcher.py."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    here = Path(__file__).parent.resolve()
    watcher_py = here / "trigger_watcher.py"
    if not watcher_py.is_file():
        print("ERROR: trigger_watcher.py not found beside main.py", file=sys.stderr)
        sys.exit(1)
    cmd = [sys.executable, str(watcher_py)] + sys.argv[1:]
    sys.exit(subprocess.call(cmd))
