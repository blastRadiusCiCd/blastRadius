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


def flag_fields(text, marker):
    """Dedicated flag fields (between value and origin) of the first
    record line containing marker; None if no such line. Bit-form
    lines carry the retirement bit at field 4, flags after it."""
    for line in text.splitlines():
        if marker in line and "|" in line:
            fields = [f.strip() for f in line.split("|")]
            if len(fields) >= 7 and fields[4] in ("0", "1"):
                return fields[5:-2]
            return fields[4:-2] if len(fields) > 6 else []
    return None


def bit_field(text, marker):
    for line in text.splitlines():
        if marker in line and "|" in line:
            fields = [f.strip() for f in line.split("|")]
            if len(fields) >= 7 and fields[4] in ("0", "1"):
                return fields[4]
    return None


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

    # promotion + serving flags ride as dedicated one-letter fields
    ff = flag_fields(acl_text(root), "version=1")
    case("register-carries-flag-fields", ff == ["G00", "S00"]
         and "serving=S" not in acl_text(root)
         and bit_field(acl_text(root), "version=1") == "0", str(ff))

    r = run(root, {**base, "action": "supersede", "rules": RULES_V2,
                   "intended_difference": "adds R-002",
                   "regression_evidence": "archive:diag-history.json"})
    case("supersede-v2", r.get("outcome") == "WRITTEN"
         and r.get("version") == 2 and "version=2" in acl_text(root)
         and os.path.exists(os.path.join(
             root, "system", "ruleset-archive",
             "RULESET_00000009@v1.json")), str(r))

    ff = flag_fields(acl_text(root), "version=2")
    case("supersede-carries-flag-fields", ff == ["G00", "S00"], str(ff))

    # -- delta RULE lines (DESIGN-2026-12-03 S3/S6 step 1) --
    import hashlib as _hl

    def rule_lines(text):
        return [ln for ln in text.splitlines() if " | RULE | " in ln]

    def rhash(rule):
        s = json.dumps(rule, sort_keys=True, separators=(",", ":"))
        return _hl.sha256(s.encode()).hexdigest()[:16]

    rl = rule_lines(acl_text(root))
    case("register-mints-rule-lines", len(rl) == 2
         and any("RULESET:00000009:R-001 version=1" in ln
                 and f"rulepin=RULESET:00000009:R-001@1:"
                     f"{rhash(RULES_V1[0])}" in ln for ln in rl)
         and any("RULESET:00000009:R-002 version=2" in ln
                 for ln in rl),
         f"{len(rl)} RULE lines after v1+v2 (v1: 1, v2 delta: 1)")

    def cite(root_, key):
        env_ = dict(os.environ, WRENCH_INDEX_DIR=root_,
                    TOOLSHOP_NOLOG="1")
        p_ = subprocess.run([sys.executable, WRENCH,
                             "--citation-status", key],
                            capture_output=True, text=True, env=env_,
                            timeout=30)
        try:
            st_ = json.loads(p_.stdout)["status"]
        except Exception:
            st_ = "error"
        return p_.returncode, st_, p_.stderr

    rc, st, _e = cite(root, f"RULESET:00000009:R-001@1:"
                            f"{rhash(RULES_V1[0])}")
    case("rule-citation-active", rc == 0 and st == "active",
         f"rc={rc} status={st}")
    rc, st, _e = cite(root, f"RULESET:00000009:R-002@2:"
                            f"{rhash(RULES_V2[1])}")
    case("rule-citation-v2-active", rc == 0 and st == "active",
         f"rc={rc} status={st}")
    rc, st, err = cite(root, "RULESET:00000009:R-001@1:"
                             "0000000000000000")
    case("rule-citation-bad-hash-fails-loud", rc == 2
         and st == "unknown" and "DEFECT" in err,
         f"rc={rc} status={st}")

    # changed + removed delta on a fresh set (root4)
    root4 = tempfile.mkdtemp(prefix="wrench-battery4-")
    seed(root4)
    base4 = {"rule_set": "RULESET:00000012",
             "cites_episode": "EP-TEST-1", "filing_id": "FILE-TEST-1"}
    rules_a = [{"rule_id": "R-001", "class": "OPERATIONAL",
                "sub_cause": None, "condition": "x"},
               {"rule_id": "R-002", "class": "EXTERNAL",
                "sub_cause": None, "condition": "y"}]
    rules_b = [{"rule_id": "R-001", "class": "OPERATIONAL",
                "sub_cause": None, "condition": "x-changed"}]
    r = run(root4, {**base4, "action": "register", "rules": rules_a})
    n_reg = len(rule_lines(acl_text(root4)))
    r = run(root4, {**base4, "action": "supersede", "rules": rules_b,
                    "intended_difference": "change R-001, drop R-002",
                    "regression_evidence": "archive:diag-history.json"})
    rl4 = rule_lines(acl_text(root4))
    case("delta-change-and-removal", r.get("outcome") == "WRITTEN"
         and n_reg == 2 and len(rl4) == 4
         and any("R-001 version=2" in ln and "supersedes=1" in ln
                 for ln in rl4)
         and any("R-002 state=removed version=2" in ln for ln in rl4),
         f"register lines={n_reg} total={len(rl4)}")
    rc, st, _e = cite(root4, f"RULESET:00000012:R-002@1:"
                             f"{rhash(rules_a[1])}")
    case("removed-rule-history-citation-resolves", rc == 0
         and st == "active", f"rc={rc} status={st}")
    rc, st, _e = cite(root4, f"RULESET:00000012:R-002@2:"
                             f"{rhash(rules_a[1])}")
    case("removed-rule-under-new-version-fails-loud", rc == 2
         and st == "unknown", f"rc={rc} status={st}")

    # backfill_rules: one-time delta registration for a version
    # appended before the RULE form existed (root5)
    root5 = tempfile.mkdtemp(prefix="wrench-battery5-")
    seed(root5)
    with open(os.path.join(root5, "system", "param-index.acl"),
              "a") as f:
        f.write("IDX:00000002 | CLASSIFIER_RULESET_00000013 | "
                "RULESET | RULESET:00000013 version=1 rules=2 "
                "pin=RULESET:00000013@1:aaaa | 0 | G00 | S00 | "
                "TEST | 2026-01-01T00:00:00Z\n")
    os.makedirs(os.path.join(root5, "system", "ruleset-archive"))
    with open(os.path.join(root5, "system", "ruleset-archive",
                           "RULESET_00000013@v1.json"), "w") as f:
        json.dump({"rule_set": "RULESET:00000013", "version": 1,
                   "pin": "RULESET:00000013@1:aaaa",
                   "rules": rules_a}, f)
    r = run(root5, {"action": "backfill_rules",
                    "rule_set": "RULESET:00000013", "version": 1,
                    "cites_episode": "EP-TEST-1",
                    "filing_id": "FILE-TEST-1"})
    n_bf = len(rule_lines(acl_text(root5)))
    r2 = run(root5, {"action": "backfill_rules",
                     "rule_set": "RULESET:00000013", "version": 1,
                     "cites_episode": "EP-TEST-1",
                     "filing_id": "FILE-TEST-1"})
    case("backfill-rules-one-time", r.get("outcome") == "WRITTEN"
         and r.get("rule_lines") == 2 and n_bf == 2
         and r2.get("outcome") == "REFUSED",
         f"first={r.get('outcome')} lines={n_bf} "
         f"second={r2.get('outcome')}")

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

    # the demotion record carries flag F as its own field, and the
    # serving flag S as its own field on the same record (S moved
    # back to v1 with the demotion).
    ff = flag_fields(acl_text(root), "demote v2")
    case("demote-carries-demotion-flag", ff == ["F00", "S00"], str(ff))

    # retirement bit on a record must be 0 or 1 (wrench refuses)
    bad_bit = json.loads(json.dumps({**base, "action": "register",
        "rule_set": "RULESET:00000011"}))
    r = run(root, {**bad_bit, "record": {
        "tool_id": "TOOL:00000078", "name": "x",
        "engine": {"kind": "metadata", "ref": "engine:x"},
        "retirement_bit": 7,
        "presence": {"artifacts": [{
            "id": "t", "kind": "file", "path": "/tmp/x",
            "own": True, "teardown": "remove",
            "rebuild": {"method": "payload"},
            "state_class": "disposable"}]},
        "battery_cases": [{"name": "smoke"}]}})
    case("record-bad-retirement-bit-refused",
         r.get("outcome") == "REFUSED"
         and "retirement_bit" in str(r.get("reason", "")), str(r)[:160])

    # retire the ruleset: append carries bit 1; citation resolves
    # retired (loud); further writes on the ID are refused.
    r = run(root, {**base, "action": "retire"})
    case("retire-ruleset-written", r.get("outcome") == "WRITTEN"
         and bit_field(acl_text(root), "retired retires=") == "1",
         str(r))
    env = dict(os.environ, WRENCH_INDEX_DIR=root, TOOLSHOP_NOLOG="1")
    p = subprocess.run([sys.executable, WRENCH, "--citation-status",
                        "RULESET:00000009"], capture_output=True,
                       text=True, env=env, timeout=30)
    case("citation-of-retired-fails-loud", p.returncode == 1
         and json.loads(p.stdout)["status"] == "retired"
         and "RETIRED" in p.stderr, p.stdout.strip()[:120])
    r = run(root, {**base, "action": "supersede", "rules": RULES_V2,
                   "intended_difference": "x",
                   "regression_evidence": "y"})
    case("retired-id-never-recycled", r.get("outcome") == "REFUSED"
         and "retired" in r.get("reason", ""), str(r)[:160])

    # retire a plain parameter slot by citation
    r = run(root, {"action": "retire", "slot": "IDX:00000001",
                   "cites_episode": "EP-TEST-1",
                   "filing_id": "FILE-TEST-1"})
    p = subprocess.run([sys.executable, WRENCH, "--citation-status",
                        "IDX:00000001"], capture_output=True,
                       text=True, env=env, timeout=30)
    case("retire-slot-citation-retired", r.get("outcome") == "WRITTEN"
         and p.returncode == 1
         and json.loads(p.stdout)["status"] == "retired", str(r))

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
         r.get("outcome") == "WRITTEN"
         and flag_fields(acl_text(root3), "restore v1") == ["S00"]
         and os.path.exists(os.path.join(
             root3, "system", "ruleset-archive",
             "RULESET_00000009@v1.json")), str(r))

    # -- authoring interface: record validation (steer 01:30) --
    good_record = {
        "tool_id": "TOOL:00000077", "name": "example-tool",
        "engine": {"kind": "metadata", "ref": "engine:example"},
        "parameters": [], "mutations": [],
        "dependencies": ["CMP:00000016"],
        "presence": {"artifacts": [{
            "id": "tool-tree", "kind": "directory",
            "path": "{toolshop}/example-tool", "own": True,
            "teardown": "remove", "rebuild": {"method": "payload"},
            "state_class": "disposable"}]},
        "battery_cases": [{"name": "smoke"}]}
    req = os.path.join(root, "validate.json")
    with open(req, "w") as f:
        json.dump(good_record, f)
    env = dict(os.environ, WRENCH_INDEX_DIR=root, TOOLSHOP_NOLOG="1")
    p = subprocess.run([sys.executable, WRENCH,
                        "--validate-record", req],
                       capture_output=True, text=True, env=env,
                       timeout=30)
    case("record-valid", p.returncode == 0
         and json.loads(p.stdout)["outcome"] == "VALID",
         p.stdout.strip()[:120])

    bad_record = json.loads(json.dumps(good_record))
    bad_record["presence"]["artifacts"][0]["state_class"] = "shared"
    bad_record["presence"]["artifacts"][0]["rebuild"] = "rerun"
    bad_record["dependencies"] = ["dispatcher-by-name"]
    with open(req, "w") as f:
        json.dump(bad_record, f)
    p = subprocess.run([sys.executable, WRENCH,
                        "--validate-record", req],
                       capture_output=True, text=True, env=env,
                       timeout=30)
    verdict = json.loads(p.stdout)
    case("record-malformed-refused", p.returncode == 1
         and verdict["outcome"] == "REFUSED"
         and len(verdict["defects"]) >= 3, str(verdict)[:200])

    r = run(root, {"action": "register", "record": good_record,
                   "cites_episode": "EP-TEST-9",
                   "filing_id": "FILE-TEST-9"})
    case("record-append-v1", r.get("outcome") == "WRITTEN"
         and r.get("version") == 1 and "TOOLDEF" in acl_text(root),
         str(r))
    ff = flag_fields(acl_text(root), "TOOLDEF")
    case("record-append-carries-flag-fields", ff == ["G00", "S00"],
         str(ff))
    r = run(root, {"action": "register", "record": good_record,
                   "cites_episode": "EP-TEST-9",
                   "filing_id": "FILE-TEST-9"})
    case("record-reregister-refused",
         r.get("outcome") == "REFUSED", str(r))

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
