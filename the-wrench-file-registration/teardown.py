#!/usr/bin/env python3
"""Born-terminable teardown wrapper over bt.py, resolved by __file__ ascent."""
import os, subprocess, sys
def find_bt():
    if os.environ.get("BT_ROOT"):
        p=os.path.join(os.environ["BT_ROOT"],"workspace/toolshop/born-terminable/bt.py")
        if os.path.exists(p): return p
    cur=os.path.dirname(os.path.abspath(__file__))
    while cur and cur!=os.path.sep:
        p=os.path.join(cur,"born-terminable","bt.py")
        if os.path.exists(p): return p
        p2=os.path.join(cur,"bt.py")
        if os.path.exists(p2) and os.path.basename(cur)=="the-wrench-file-registration": return p2
        cur=os.path.dirname(cur)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),"bt.py")
if __name__=="__main__":
    here=os.path.dirname(os.path.abspath(__file__))
    sys.exit(subprocess.call([sys.executable, find_bt(), "teardown", here]))
