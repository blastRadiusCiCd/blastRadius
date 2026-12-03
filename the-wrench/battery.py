#!/usr/bin/env python3
"""Battery for the-wrench. Each case runs wrench.py as a subprocess
against a sandbox index (WRENCH_INDEX_DIR) seeded in a temp dir.
CASE lines follow the promotion harness format; exit 0 only if
every must-pass case passes."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WRENCH = os.path.join(HERE, "wrench.py")

RULES_V1 = [{"rule_id": "R-001", "class": "OPERATIONAL",
             "condition": "x"}]
RULES_V2 = [{"rule_id": "R-001", "class": "OPERATIONAL",
             "condition": "x"},
            {"rule_id": "R-002", "class": "EXTERNAL",
             "condition": "y"}]


def seed(root):
    os.makedirs(os.path.join(root, "system"))
    os.makedirs(os.path.join(root, "incoming"))
    with open(os.path.join(root, "system", "param-index.acl"), "w") as f:
        f.write("IDX:00000001 | SEED | INT | 1 | TEST | "
                "2026-01-01T00:00:00Z\n")
    with open(os.path.join(root, "incoming", "aql_params.json"),
              "w") as f:
        json.dump({"version": 1}, f)


def run(root, request):
    req = os.path.join(root, "request.json")
    with open(req, "w") as f:
        json.dump(request, f)
    env = dict(os.environ, WRENCH_INDEX_DIR=root, TOOLSHOP_NOLOG="1")
    p = subprocess.run([sys.executable, WRENCH, req],
                       capture_output=True, text=True, env=env,
                       timeout=30)
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"outcome": "ERROR", "stdout": p.stdout,
                "stderr": p.stderr}


def acl_text(root):
    with open(os.path.join(root, "system", "param-index.acl")) as f:
        return f.read()


def main():
    failures = 0

    def case(name, ok, detail=""):
        nonlocal failures
        print(f"CASE {name} {'PASS' if ok else 'FAIL'} must")
        print(f"  detail: {detail}")
        failures += 0 if ok else 1

    root = tempfile.mkdtemp(prefix="wrench-battery-")
    seed(root)
    base = {"rule_set": "RULESET:00000009", "rules": RULES_V1,
            "cites_episode": "EP-TEST-1", "filing_id": "FILE-TEST-1"}

    r = run(root, {**base, "action": "register"})
    case("register-v1", r.get("outcome") == "WRITTEN"
         and r.get("version") == 1 and "RULESET:00000009@1:" in
         r.get("pin", "") and "version=1" in acl_text(root)
         and os.path.exists(os.path.join(
             root, "system", "ruleset-archive",
             "RULESET_00000009@v1.json")), str(r))

    r = run(root, {**base, "action": "supersede", "rules": RULES_V2,
                   "intended_difference": "adds R-002",
                   "regression_evidence": "archive:diag-history.json"})
    case("supersede-v2", r.get("outcome") == "WRITTEN"
         and r.get("version") == 2 and "version=2" in acl_text(root)
         and os.path.exists(os.path.join(
             root, "system", "ruleset-archive",
             "RULESET_00000009@v1.json")), str(r))

    before = acl_text(root)
    r = run(root, {**base, "action": "supersede", "rules": RULES_V2,
                   "regression_evidence": "archive:diag-history.json"})
    case("supersede-without-difference-refused",
         r.get("outcome") == "REFUSED" and acl_text(root) == before,
         str(r))

    r = run(root, {"action": "register", "rule_set": "RULESET:00000010",
                   "rules": RULES_V1, "filing_id": "FILE-TEST-2"})
    case("no-episode-citation-refused",
         r.get("outcome") == "REFUSED" and "RULESET:00000010"
         not in acl_text(root), str(r))

    r = run(root, {**base, "action": "edit", "rules": RULES_V2})
    case("in-place-edit-refused", r.get("outcome") == "REFUSED"
         and acl_text(root) == before, str(r))

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
