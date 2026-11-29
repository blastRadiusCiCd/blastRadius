#!/usr/bin/env python3
#!/usr/bin/env python3
# Test executor: succeeds unless the package payload says fail.
import json, os, sys
pkg = sys.argv[1]
with open(os.path.join(pkg, "package.json")) as f:
    m = json.load(f)
with open(os.path.join(pkg, "return.txt"), "w") as f:
    f.write("stub executed " + m["id"] + "\n")
sys.exit(3 if m.get("payload", {}).get("fail") else 0)
