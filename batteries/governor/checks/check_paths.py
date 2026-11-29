import json, os
def check(pkg):
    try:
        with open(os.path.join(pkg, "package.json")) as f:
            m = json.load(f)
    except Exception:
        return False, "envelope unreadable (see envelope check)"
    declared = m.get("payload", {}).get("paths")
    if not declared:
        return True, "no path scope declared"
    declared = set(declared)
    stray = []
    for root, _d, files in os.walk(pkg):
        for fn in files:
            rel = os.path.relpath(os.path.join(root, fn), pkg)
            if rel not in declared and rel != "package.json":
                stray.append(rel)
    if stray:
        return False, "files outside declared scope: " + ", ".join(sorted(stray))
    return True, "all files within declared scope"
