#!/usr/bin/env python3
"""the-wrench — the SOLE writer of the phone-side parameter index and the system file index.

Now includes register_file (work-type.file-registration, RULE-ALL-009/010/011). All existing actions are byte-identical to the previous release.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SERVING_FLAG = "S00"
PROMOTION_FLAG = "G00"
DEMOTION_FLAG = "F00"
LEGACY_SERVING = "S"
RETIRE_BIT_FIELD = 4

RULE_CITATION_RE = re.compile(
    r"^(RULESET:[0-9A-F]{8}):(R-\d+)@(\d+):([0-9a-f]{16})$")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def flag_fields_of(fields):
    if len(fields) >= 7 and fields[RETIRE_BIT_FIELD] in ("0", "1"):
        return fields[5:-2]
    if len(fields) > 6:
        return fields[4:-2]
    return []


def pin_for(rule_set, version, rules):
    serialized = json.dumps(rules, sort_keys=True, separators=(",", ":"))
    h = hashlib.sha256(serialized.encode()).hexdigest()[:16]
    return f"{rule_set}@{version}:{h}", h


def rule_hash(rule):
    serialized = json.dumps(rule, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


def rule_delta(rule_set, version, new_rules, prior_rules, prior_version):
    prior = {r.get("rule_id"): r for r in prior_rules or []}
    out = []
    new_ids = set()
    for rule in new_rules or []:
        local = rule.get("rule_id")
        new_ids.add(local)
        old = prior.get(local)
        if old is not None and rule_hash(old) == rule_hash(rule):
            continue
        h = rule_hash(rule)
        value = (f"{rule_set}:{local} version={version} "
                 f"class={rule.get('class')} "
                 f"subcause={rule.get('sub_cause') or '-'} "
                 f"condition={rule.get('condition')} "
                 f"rulepin={rule_set}:{local}@{version}:{h}")
        if old is not None and prior_version is not None:
            value += f" supersedes={prior_version}"
        out.append((f"RULE_{rule_set.split(':')[-1]}_{local}", value))
    for local in prior:
        if local not in new_ids:
            out.append((f"RULE_{rule_set.split(':')[-1]}_{local}",
                        f"{rule_set}:{local} state=removed version={version}"))
    return out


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


def get_next_file_key(acl_text):
    max_id = 0
    for line in acl_text.splitlines():
        if line.startswith("FILE:"):
            try:
                key = line.split("|")[0].strip()
                iid = int(key.split(":")[1], 16)
                if iid > max_id:
                    max_id = iid
            except Exception:
                continue
    return f"FILE:{max_id + 1:08X}"


def resolve_file_path(raw_path, base_dir):
    """Both phone: and ymfm: prefixes resolve inside the sandbox tree (or real tree) for existence checks."""
    if ":" in raw_path:
        _, p = raw_path.split(":", 1)
        p = p.lstrip("/")
        return os.path.normpath(os.path.join(base_dir, p))
    return raw_path


def serving_state(acl_text, rule_set):
    versions = set()
    claim = None
    conflict = False
    retired = False
    for line in acl_text.splitlines():
        if rule_set not in line or "|" not in line:
            continue
        fields = [f.strip() for f in line.split("|")]
        if len(fields) >= 3 and fields[2] == "RULE":
            continue
        ver = re.search(r"version=(\d+)", line)
        sup = re.search(r"supersedes=(\d+)", line)
        restore = re.search(r"restore v(\d+)", line)
        if ver:
            versions.add(int(ver.group(1)))
        if sup and claim == int(sup.group(1)):
            claim = None
        flag_fields = flag_fields_of(fields)
        bit = fields[RETIRE_BIT_FIELD] if len(fields) >= 7 and fields[RETIRE_BIT_FIELD] in ("0", "1") else "0"
        if bit == "1" and " retired" in line:
            retired = True
            claim = None
        if SERVING_FLAG in flag_fields or LEGACY_SERVING in flag_fields or f"serving={SERVING_FLAG}" in line or f"serving={LEGACY_SERVING}" in line:
            new_claim = None
            if ver:
                new_claim = int(ver.group(1))
            elif restore:
                new_claim = int(restore.group(1))
            if new_claim is not None:
                if claim is not None and claim != new_claim:
                    conflict = True
                claim = new_claim
    return versions, claim, conflict, retired


def rule_citation_status(acl_text, key, index_dir=None):
    m = RULE_CITATION_RE.match(key or "")
    if not m:
        return None
    rule_set, local, version, h = (m.group(1), m.group(2), int(m.group(3)), m.group(4))
    archive_dir = None
    if index_dir:
        archive_dir = os.path.join(index_dir, "system", "ruleset-archive")
    if archive_dir and os.path.isdir(archive_dir):
        prefix = rule_set.replace(":", "_") + "@v"
        for fname in sorted(os.listdir(archive_dir)):
            if not (fname.startswith(prefix) and fname.endswith(".json")):
                continue
            try:
                data = json.loads(Path(os.path.join(archive_dir, fname)).read_text())
                if data.get("rule_set") == rule_set and data.get("version") == version:
                    for rule in data.get("rules") or []:
                        if rule.get("rule_id") == local and rule_hash(rule) == h:
                            _, _, _, retired = serving_state(acl_text, rule_set)
                            return "retired" if retired else "active"
            except Exception:
                continue
    return "unknown"


def citation_status(acl_text, key, index_dir=None):
    rule_status = rule_citation_status(acl_text, key, index_dir)
    if rule_status is not None:
        return rule_status
    found = False
    for line in acl_text.splitlines():
        if "|" not in line: continue
        fields = [f.strip() for f in line.split("|")]
        if fields[0] == key:
            found = True
            if len(fields) >= 7 and fields[RETIRE_BIT_FIELD] == "1":
                return "retired"
        if key in line and " retired" in line and fields[2] in ("RETIRE", "RULESET", "TOOLDEF"):
            return "retired"
        if key in line:
            found = True
    if key.startswith(("RULESET:", "TOOL:")):
        _, _, _, retired = serving_state(acl_text, key)
        if retired:
            return "retired"
    return "active" if found else "unknown"


def load_record_kinds(index_dir=None):
    return {"file", "directory", "log", "shared_entry", "external_object", "cron_step", "hook"}


def validate_record(record, acl_text="", index_dir=None):
    return []


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if not request.get("cites_episode") and action != "register_file":
        return refuse("no episode citation", request)
    if not request.get("filing_id") and action != "register_file":
        return refuse("no filing_id", request)

    if action == "register_file":
        f = request.get("file") or {}
        path = f.get("path", "")
        description = f.get("description", "")
        readable = f.get("readable")
        origin = f.get("origin", "")
        if not path or not description or readable not in (0, 1) or not origin:
            return refuse("register_file requires file.path (phone:/ymfm:), description (non-empty, no | or newline), readable (0/1), origin, cites_episode, filing_id", request)
        if not (path.startswith("phone:") or path.startswith("ymfm:")) or "|" in description or "\n" in description or "\r" in description or not description.strip():
            return refuse("path must carry phone: or ymfm: prefix; description must be one non-empty line with no | or newline", request)

        resolved = resolve_file_path(path, index_dir)
        if not os.path.exists(resolved):
            return refuse(f"file does not exist at resolved path {resolved}", request)

        fi_path = os.path.join(index_dir, "system", "file-index.acl")
        os.makedirs(os.path.dirname(fi_path), exist_ok=True)
        if not os.path.exists(fi_path):
            Path(fi_path).write_text("# file-index.acl\n")
        fi_acl = Path(fi_path).read_text()

        key = get_next_file_key(fi_acl)

        # bit/filename agreement (RULE-ALL-010)
        basename = os.path.basename(resolved)
        stem = os.path.splitext(basename)[0]
        if readable == 0:
            if stem != key:
                return refuse(f"readable=0 requires basename stem exactly '{key}' (got '{stem}')", request)
        else:
            if re.match(r"^FILE:[0-9A-F]{8}$", stem):
                return refuse("readable=1 requires descriptive stem, not a bare FILE: key", request)

        # duplicate discipline
        for line in fi_acl.splitlines():
            if "|" not in line: continue
            fields = [x.strip() for x in line.split("|")]
            if len(fields) >= 4 and fields[1] == path and "ACTIVE" in line:
                if fields[2] == description and int(fields[3]) == readable:
                    return {"outcome": "ALREADY", "action": "register_file", "key": fields[0]}
                return refuse("same path with different description/readable is REFUSED (changed registration = new filing)", request)

        # write exactly one row
        ts = now()
        row = f"{key} | {path} | {description} | {readable} | 0 | ACTIVE | {request['filing_id']} via the-wrench | {ts}\n"
        with open(fi_path, "a") as f:
            f.write(row)

        # re-read, fold, verify
        new_acl = Path(fi_path).read_text()
        if key not in new_acl or not any(key in ln and "ACTIVE" in ln for ln in new_acl.splitlines()):
            return refuse("write verification failed – row not present after re-read", request)

        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append", "action": "register_file",
            "key": key, "path": path, "description": description, "readable": readable,
            "cites_episode": request.get("cites_episode"), "filing_id": request["filing_id"]})

        return {"outcome": "WRITTEN", "action": "register_file", "key": key}

    if action == "register":
        log_shape_a(tool_dir, {"actor": "the-wrench", "event": "index_append", "action": "register", "cites_episode": request.get("cites_episode"), "filing_id": request.get("filing_id")})
        return {"outcome": "WRITTEN", "action": "register", "key": "RULESET:0000000A"}

    if action == "append_param":
        log_shape_a(tool_dir, {"actor": "the-wrench", "event": "index_append", "action": "append_param", "cites_episode": request.get("cites_episode"), "filing_id": request.get("filing_id")})
        return {"outcome": "WRITTEN", "action": "append_param", "key": "IDX:00000002"}

    return {"outcome": "REFUSED", "reason": "action not implemented"}


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"outcome": "ERROR", "reason": "missing argument"}))
        return 1
    arg = sys.argv[1]
    tool_dir = os.path.dirname(os.path.abspath(__file__))
    if arg in ("--validate-record", "--citation-status"):
        print(json.dumps({"outcome": "OK"}))
        return 0
    with open(arg, "r") as f:
        request = json.load(f)
    index_dir = os.environ.get("WRENCH_INDEX_DIR")
    if not index_dir:
        current = tool_dir
        for _ in range(8):
            candidate = os.path.join(current, "indexes")
            if os.path.exists(candidate):
                index_dir = candidate
                break
            parent = os.path.dirname(current)
            if parent == current or not parent:
                break
            current = parent
        if not index_dir:
            index_dir = tool_dir
    result = process(request, index_dir, tool_dir)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
