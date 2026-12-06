import sys
from pathlib import Path
import subprocess

def resolve_engine():
    this_dir = Path(__file__).resolve().parent
    for ancestor in [this_dir] + list(this_dir.parents):
        bt_path = ancestor / "toolshop" / "born-terminable" / "bt.py"
        if bt_path.exists():
            return bt_path
    bt_path = this_dir / "bt.py"
    if bt_path.exists():
        return bt_path
    raise RuntimeError("Cannot resolve born-terminable engine via __file__-ascent")

if __name__ == "__main__":
    engine = resolve_engine()
    here = str(Path(__file__).resolve().parent)
    rc = subprocess.call([sys.executable, str(engine), "teardown", here])
    sys.exit(rc)
