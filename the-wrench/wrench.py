#!/usr/bin/env python3
"""the-wrench — the SOLE writer of the phone-side parameter index.

Append-only rule registrations and supersessions for classifier rule
sets land through this tool and nothing else: not the evaluator, not
the maintenance actor, not the classifier, not a hand edit.

Discipline (settled 2026-12-03 01:23-01:24):
- Nobody CHANGES a rule. A changed rule is a new appended
  registration that supersedes the old one and bumps the rule-set
  version; the superseded version's full rules are archived beside
  the index and stay citable forever (past diagnoses cite them).
- ORIGIN: the evaluator proposes (from a resolved UNKNOWN episode),
  filed through the pipeline with the episode evidence attached.
- WRITE: this tool, processing the queued request the pipeline hands
  it at promotion. Correct-by-supersede only — no in-place edit
  action exists.
- AUTHORIZATION: the pipeline (recompile + boot camp + regression
  over historical diagnosis records). A supersede request must name
  its intended difference and carry its regression evidence, or it
  is refused here as incomplete.
- Every write is logged Shape A with the filing/episode citation.

Index layout (dir from WRENCH_INDEX_DIR, default the ymfm indexes):
  system/param-index.acl        (index of record, appended)
  system/ruleset-archive/       (full rules per version, citable)
  incoming/aql_params.json      (working copy; classifier section
                                 points at the live version)
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

DEFAULT_INDEX_DIR = "/home/blast-radius/workspace/indexes"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pin_for(rule_set, version, rules):
    serialized = json.dumps(rules, sort_keys=True, separators=(",", ":"))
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


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if action not in ("register", "supersede"):
        return refuse(f"unknown action {action!r}: the wrench only "
                      "appends registrations and supersessions; "
                      "in-place edits do not exist", request)
    if not request.get("cites_episode"):
        return refuse("no episode citation: every registration cites "
                      "the episode/filing that taught it", request)
    if not request.get("filing_id"):
        return refuse("no filing_id: writes are authorized by a "
                      "pipeline filing, cited on the record", request)
    rules = request.get("rules")
    if not isinstance(rules, list) or not rules:
        return refuse("rules must be a non-empty list", request)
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

    with open(aql_path) as f:
        aql = json.load(f)
    live = (aql.get("classifier") or {})
    live_set = live.get("rule_set")
    live_ver = live.get("version", 0)

    if action == "register":
        if live_set == rule_set:
            return refuse(f"{rule_set} already registered at v"
                          f"{live_ver}; use supersede", request)
        version = 1
    else:  # supersede
        if live_set != rule_set:
            return refuse(f"cannot supersede {rule_set}: live rule "
                          f"set is {live_set}", request)
        if not request.get("intended_difference"):
            return refuse("supersede must name its intended "
                          "difference from the prior version", request)
        if not request.get("regression_evidence"):
            return refuse("supersede must carry regression evidence "
                          "over the historical diagnosis records",
                          request)
        version = live_ver + 1

    pin, h = pin_for(rule_set, version, rules)
    os.makedirs(archive_dir, exist_ok=True)
    archive_path = os.path.join(
        archive_dir, f"{rule_set.replace(':', '_')}@v{version}.json")
    if os.path.exists(archive_path):
        return refuse(f"archive for {rule_set}@v{version} already "
                      "exists; versions are never overwritten", request)
    with open(archive_path, "w") as f:
        json.dump({"rule_set": rule_set, "version": version,
                   "pin": pin, "rules": rules,
                   "cites_episode": request["cites_episode"],
                   "filing_id": request["filing_id"],
                   "intended_difference":
                       request.get("intended_difference"),
                   "written_at": now()}, f, indent=1)

    slot = f"IDX:{next_slot:08X}"
    line = (f"{slot} | CLASSIFIER_RULESET_{rule_set.split(':')[-1]} | "
            f"RULESET | {rule_set} version={version} "
            f"rules={len(rules)} pin={pin} | "
            f"{request['filing_id']} via the-wrench | {now()}\n")
    with open(acl_path, "a") as f:
        f.write(line)

    aql["classifier"] = {"rule_set": rule_set, "version": version,
                         "pin": pin, "rules": rules}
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
            "slot": slot, "archive": archive_path}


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
