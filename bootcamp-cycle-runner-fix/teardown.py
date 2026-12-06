import subprocess
import sys
from pathlib import Path

def _find_root():
    p = Path(__file__).resolve().parent
    while p != p.parent:
        if (p / "REGISTRY.json").exists() and (p / "born-terminable" / "bt.py").exists():
            return p
        p = p.parent
    raise RuntimeError("root resolution failed")

if __name__ == "__main__":
    root = _find_root()
    BT = root / "born-terminable" / "bt.py"
    tool_dir = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent)
    rc = subprocess.run([sys.executable, str(BT), "teardown", tool_dir]).returncode
    sys.exit(rc)
