#!/usr/bin/env python3
"""the-wrench — the SOLE writer of the phone-side parameter index.

Append-only rule registrations and supersessions for classifier rule
sets land through this tool and nothing else: not the evaluator, not
the maintenance actor, not the classifier, not a hand edit.

Discipline (settled 2026-12-03 01:23-01:29):
- Nobody CHANGES a rule. A changed rule is a new appended
  registration that supersedes the old one and bumps the rule-set
  version; the superseded version's full rules are archived beside
  the index and stay citable forever (past diagnoses cite them).
- VERSIONING: version 1 is the ORIGINAL definition under an ID. A
  repaired/replaced/rule-updated tool is the next version under the
  SAME ID — max existing version + 1. Requests carry no version:
  register refuses an ID that already has versions, and supersede
  assigns max+1 itself, so a non-max+1 append is impossible.
- SERVING FLAG (flag S in flag-index.acl): the serving version of a
  tool/rule-set is marked by the flag on its index record — exactly
  ONE serving flag per ID at any time. The wrench owns moving it:
  a supersede append carries supersedes=<old> + serving=S in the
  same write, retiring the old claim by citation. A demotion record
  moves the flag back to the highest non-demoted version. Selection
  reads the flag, not version arithmetic; if flag and max version
  ever disagree, the flag wins and the disagreement is a defect.
  INVARIANT: zero or two active serving claims on one ID = the
  write REFUSES and the state is surfaced as a defect, never
  silently fixed.
- ORIGIN: the evaluator proposes (from a resolved UNKNOWN episode),
  filed through the pipeline with the episode evidence attached.
- AUTHORIZATION: the pipeline (recompile + boot camp + regression
  over historical diagnosis records). A supersede request must name
  its intended difference and carry its regression evidence.
- Every write is logged Shape A with the filing/episode citation.

Index layout (dir from WRENCH_INDEX_DIR, default the ymfm indexes):
  system/param-index.acl        (index of record, appended)
  system/ruleset-archive/       (full rules per version, citable)
  incoming/aql_params.json      (working copy; classifier section
                                 points at the serving version)
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

DEFAULT_INDEX_DIR = "/home/blast-radius/workspace/indexes"
SERVING_FLAG = "S"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pin_for(rule_set, version, rules):
    serialized = json.dumps(rules, sort_keys=True,
                            separators=(",", ":"))
    h = hashlib.sha256(serialized.encode()).hexdigest()[:16]
    return f"{rule_set}@{version}:{h}", h


def log_shape_a(tool_dir, record):
    if os.environ.get("TOOLSHOP_NOLOG"):
        return
    record = {"ts": now(), **record}
    logdir = os.path.join(tool_dir, "logs")
    os.makedirs(logdir, exist_ok=True)
    with open(os.path.join(logdir, "wrench.jsonl"), "a") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")


def refuse(reason, request):
    return {"outcome": "REFUSED", "reason": reason,
            "rule_set": request.get("rule_set")}


def serving_state(acl_text, rule_set):
    """Fold the set's records in order. Returns (versions, claim,
    conflict): claim = the version holding the active serving flag;
    a record retires a claim only by citing supersedes=<version>;
    a serving record that does not retire the standing claim first
    is a second active claim -> conflict."""
    versions = set()
    claim = None
    conflict = False
    for line in acl_text.splitlines():
        if rule_set not in line or "|" not in line:
            continue
        ver = re.search(r"version=(\d+)", line)
        sup = re.search(r"supersedes=(\d+)", line)
        restore = re.search(r"restore v(\d+)", line)
        if ver:
            versions.add(int(ver.group(1)))
        if sup and claim == int(sup.group(1)):
            claim = None
        if f"serving={SERVING_FLAG}" in line:
            new_claim = None
            if ver:
                new_claim = int(ver.group(1))
            elif restore:
                new_claim = int(restore.group(1))
            if new_claim is not None:
                if claim is not None and claim != new_claim:
                    conflict = True
                claim = new_claim
    return versions, claim, conflict


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if action not in ("register", "supersede", "demote",
                      "restore"):
        return refuse(f"unknown action {action!r}: the wrench only "
                      "appends registrations, supersessions and "
                      "demotions; in-place edits do not exist",
                      request)
    if not request.get("cites_episode"):
        return refuse("no episode citation: every registration cites "
                      "the episode/filing that taught it", request)
    if not request.get("filing_id"):
        return refuse("no filing_id: writes are authorized by a "
                      "pipeline filing, cited on the record", request)
    rule_set = request.get("rule_set")
    if not rule_set:
        return refuse("no rule_set named", request)

    acl_path = os.path.join(index_dir, "system", "param-index.acl")
    aql_path = os.path.join(index_dir, "incoming", "aql_params.json")
    archive_dir = os.path.join(index_dir, "system", "ruleset-archive")
    with open(acl_path) as f:
        acl = f.read()
    slots = [ln.split("|")[0].strip() for ln in acl.splitlines()
             if ln.startswith("IDX:")]
    next_slot = max(int(s.split(":")[1], 16) for s in slots) + 1
    slot = f"IDX:{next_slot:08X}"
    name = f"CLASSIFIER_RULESET_{rule_set.split(':')[-1]}"

    versions, claim, conflict = serving_state(acl, rule_set)
    if conflict:
        return refuse(f"DEFECT: two active serving flags "
                      f"(flag {SERVING_FLAG}) on {rule_set}; the "
                      "wrench refuses to write over a broken "
                      "invariant — surface and repair the index "
                      "state first", request)
    if versions and claim is None and action != "restore":
        return refuse(f"DEFECT: {rule_set} has versions "
                      f"{sorted(versions)} but no serving flag; the "
                      "wrench refuses until the state is repaired "
                      "(a restore append is the repair path)",
                      request)

    with open(aql_path) as f:
        aql = json.load(f)

    def archive_path(version):
        return os.path.join(
            archive_dir,
            f"{rule_set.replace(':', '_')}@v{version}.json")

    def append_record(value, origin):
        line = (f"{slot} | {name} | RULESET | {value} | {origin} via "
                f"the-wrench | {now()}\n")
        with open(acl_path, "a") as f:
            f.write(line)
        return line

    if action == "restore":
        good = request.get("restore_version")
        if good is None or good not in versions:
            return refuse(f"restore target v{good} is not a "
                          "registered version of the set", request)
        if claim is not None:
            return refuse(f"a serving flag already stands on "
                          f"v{claim}; use demote to move it", request)
        if os.path.exists(archive_path(good)):
            with open(archive_path(good)) as f:
                restored = json.load(f)
        elif (aql.get("classifier") or {}).get("version") == good \
                and (aql.get("classifier") or {}).get("rule_set") \
                == rule_set:
            # bootstrap repair: the version predates the archive;
            # its rules stand in the working copy — archive them
            # as part of this append so the version is citable.
            sec = aql["classifier"]
            os.makedirs(archive_dir, exist_ok=True)
            restored = {"rule_set": rule_set, "version": good,
                        "pin": sec["pin"], "rules": sec["rules"],
                        "cites_episode": request["cites_episode"],
                        "filing_id": request["filing_id"],
                        "written_at": now()}
            with open(archive_path(good), "w") as f:
                json.dump(restored, f, indent=1)
        else:
            return refuse(f"no archived or working-copy rules "
                          f"for v{good} to restore", request)
        append_record(
            f"{rule_set} restore v{good} pin={restored['pin']} "
            f"serving={SERVING_FLAG}", request["filing_id"])
        aql["classifier"] = {"rule_set": rule_set, "version": good,
                             "pin": restored["pin"],
                             "rules": restored["rules"],
                             "serving_flag": SERVING_FLAG}
        with open(aql_path, "w") as f:
            json.dump(aql, f, indent=1)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": "restore", "rule_set": rule_set,
            "restore_version": good, "pin": restored["pin"],
            "slot": slot, "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": "restore",
                "rule_set": rule_set, "version": good,
                "pin": restored["pin"], "slot": slot}

    if action == "demote":
        bad = request.get("demote_version")
        good = request.get("restore_version")
        if bad is None or good is None:
            return refuse("demote requires demote_version and "
                          "restore_version", request)
        if claim != bad:
            return refuse(f"cannot demote v{bad}: the serving flag "
                          f"is on v{claim}", request)
        if good not in versions or not os.path.exists(
                archive_path(good)):
            return refuse(f"restore target v{good} has no archived "
                          "record to serve", request)
        with open(archive_path(good)) as f:
            restored = json.load(f)
        append_record(
            f"{rule_set} demote v{bad} restore v{good} "
            f"pin={restored['pin']} serving={SERVING_FLAG} "
            f"supersedes={bad}", request["filing_id"])
        aql["classifier"] = {"rule_set": rule_set, "version": good,
                             "pin": restored["pin"],
                             "rules": restored["rules"],
                             "serving_flag": SERVING_FLAG}
        with open(aql_path, "w") as f:
            json.dump(aql, f, indent=1)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": "demote", "rule_set": rule_set,
            "demote_version": bad, "restore_version": good,
            "pin": restored["pin"], "slot": slot,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": "demote",
                "rule_set": rule_set, "version": good,
                "pin": restored["pin"], "slot": slot}

    rules = request.get("rules")
    if not isinstance(rules, list) or not rules:
        return refuse("rules must be a non-empty list", request)

    if action == "register":
        if versions:
            return refuse(f"{rule_set} already has versions "
                          f"{sorted(versions)}; a version-1 append "
                          "for an existing ID is refused — use "
                          "supersede", request)
        version = 1
        value_extra = f"serving={SERVING_FLAG}"
    else:  # supersede
        if not versions:
            return refuse(f"cannot supersede {rule_set}: no "
                          "registered version exists", request)
        if not request.get("intended_difference"):
            return refuse("supersede must name its intended "
                          "difference from the prior version", request)
        if not request.get("regression_evidence"):
            return refuse("supersede must carry regression evidence "
                          "over the historical diagnosis records",
                          request)
        version = max(versions) + 1
        value_extra = (f"supersedes={claim} serving={SERVING_FLAG}")

    pin, h = pin_for(rule_set, version, rules)
    os.makedirs(archive_dir, exist_ok=True)
    if os.path.exists(archive_path(version)):
        return refuse(f"archive for {rule_set}@v{version} already "
                      "exists; versions are never overwritten",
                      request)
    with open(archive_path(version), "w") as f:
        json.dump({"rule_set": rule_set, "version": version,
                   "pin": pin, "rules": rules,
                   "cites_episode": request["cites_episode"],
                   "filing_id": request["filing_id"],
                   "intended_difference":
                       request.get("intended_difference"),
                   "written_at": now()}, f, indent=1)
    append_record(f"{rule_set} version={version} rules={len(rules)} "
                  f"pin={pin} {value_extra}", request["filing_id"])
    aql["classifier"] = {"rule_set": rule_set, "version": version,
                         "pin": pin, "rules": rules,
                         "serving_flag": SERVING_FLAG}
    with open(aql_path, "w") as f:
        json.dump(aql, f, indent=1)
    log_shape_a(tool_dir, {
        "actor": "the-wrench", "event": "index_append",
        "action": action, "rule_set": rule_set, "version": version,
        "pin": pin, "slot": slot,
        "cites_episode": request["cites_episode"],
        "filing_id": request["filing_id"]})
    return {"outcome": "WRITTEN", "action": action,
            "rule_set": rule_set, "version": version, "pin": pin,
            "slot": slot, "archive": archive_path(version)}


def main(argv):
    if len(argv) != 2:
        print("usage: wrench.py <registration-request.json>")
        return 2
    with open(argv[1]) as f:
        request = json.load(f)
    index_dir = os.environ.get("WRENCH_INDEX_DIR", DEFAULT_INDEX_DIR)
    tool_dir = os.path.dirname(os.path.abspath(__file__))
    result = process(request, index_dir, tool_dir)
    print(json.dumps(result, indent=1))
    return 0 if result["outcome"] == "WRITTEN" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
