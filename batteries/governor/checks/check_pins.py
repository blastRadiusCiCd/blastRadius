import hashlib, json, os
def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
def check(pkg):
    mf = os.path.join(pkg, "manifest.json")
    if not os.path.isfile(mf):
        return True, "no manifest in package (pin check not applicable)"
    try:
        with open(mf, encoding="utf-8") as f:
            entries = json.load(f)
    except Exception:
        return False, "manifest unparseable"
    for e in entries:
        name = e.get("name", "")
        if not name or ".." in name.split("/"):
            return False, f"bad manifest name '{name}'"
        p = os.path.join(pkg, name)
        if not os.path.isfile(p):
            return False, f"listed file missing: {name}"
        if os.path.getsize(p) != e.get("bytes"):
            return False, f"byte count mismatch: {name}"
        if _sha(p) != e.get("sha256"):
            return False, f"sha256 mismatch: {name}"
    return True, "all pins verify"
