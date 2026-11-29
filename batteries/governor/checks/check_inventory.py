import json, os
def check(pkg):
    """Validates rule-inventory.json when a package carries one
    (the GOV-100 Phase 1 artifact). Absent = not applicable."""
    p = os.path.join(pkg, "rule-inventory.json")
    if not os.path.isfile(p):
        return True, "no rule inventory in package (not applicable)"
    try:
        with open(p, encoding="utf-8") as f:
            inv = json.load(f)
    except Exception:
        return False, "rule inventory unparseable"
    cov = inv.get("coverage")
    if not cov or not cov.get("documents_found"):
        return False, "inventory lacks a coverage statement"
    rules = inv.get("rules")
    if not isinstance(rules, list) or not rules:
        return False, "inventory has no rules"
    seen = set()
    for r in rules:
        rid = r.get("id")
        if not rid:
            return False, "a rule has no id"
        if rid in seen:
            return False, f"duplicate rule id: {rid}"
        seen.add(rid)
        for field in ("source", "obligation", "checkable"):
            if field not in r:
                return False, f"rule {rid} missing '{field}'"
        if r["checkable"] and not r.get("check"):
            return False, f"rule {rid} claims checkable but names no check"
    return True, f"inventory valid: {len(rules)} rules, coverage stated"
