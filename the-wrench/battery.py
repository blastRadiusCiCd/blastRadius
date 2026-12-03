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

    # -- serving-flag invariant + demotion (steer 2026-12-03 01:28) --
    r = run(root, {**base, "action": "demote", "demote_version": 2,
                   "restore_version": 1})
    aql_now = json.load(open(os.path.join(
        root, "incoming", "aql_params.json")))
    case("demote-restores-v1", r.get("outcome") == "WRITTEN"
         and r.get("version") == 1
         and aql_now["classifier"]["version"] == 1
         and "restore v1" in acl_text(root), str(r))

    # two active serving flags on one ID: seeded by hand, no
    # supersedes citation retiring the first claim.
    root2 = tempfile.mkdtemp(prefix="wrench-battery2-")
    seed(root2)
    with open(os.path.join(root2, "system", "param-index.acl"),
              "a") as f:
        f.write("IDX:00000002 | CLASSIFIER_RULESET_00000009 | "
                "RULESET | RULESET:00000009 version=1 rules=1 "
                "pin=RULESET:00000009@1:aaaa serving=S | F | "
                "2026-01-01T00:00:00Z\n")
        f.write("IDX:00000003 | CLASSIFIER_RULESET_00000009 | "
                "RULESET | RULESET:00000009 version=2 rules=1 "
                "pin=RULESET:00000009@2:bbbb serving=S | F | "
                "2026-01-01T00:00:00Z\n")
    before2 = acl_text(root2)
    r = run(root2, {**base, "action": "supersede", "rules": RULES_V2,
                    "intended_difference": "x",
                    "regression_evidence": "y"})
    case("two-serving-flags-refused",
         r.get("outcome") == "REFUSED" and "DEFECT" in
         r.get("reason", "") and acl_text(root2) == before2, str(r))

    # restore places the flag on a pre-flag (bootstrap) version.
    root3 = tempfile.mkdtemp(prefix="wrench-battery3-")
    seed(root3)
    with open(os.path.join(root3, "system", "param-index.acl"),
              "a") as f:
        f.write("IDX:00000002 | CLASSIFIER_RULESET_00000009 | "
                "RULESET | RULESET:00000009 version=1 rules=1 "
                "pin=RULESET:00000009@1:a9ff573f561e39d3 | F | "
                "2026-01-01T00:00:00Z\n")
    with open(os.path.join(root3, "incoming", "aql_params.json"),
              "w") as f:
        json.dump({"classifier": {
            "rule_set": "RULESET:00000009", "version": 1,
            "pin": "RULESET:00000009@1:a9ff573f561e39d3",
            "rules": RULES_V1}}, f)
    r = run(root3, {**base, "action": "restore", "restore_version": 1})
    case("restore-places-serving-flag",
         r.get("outcome") == "WRITTEN" and "serving=S" in
         acl_text(root3) and os.path.exists(os.path.join(
             root3, "system", "ruleset-archive",
             "RULESET_00000009@v1.json")), str(r))

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
