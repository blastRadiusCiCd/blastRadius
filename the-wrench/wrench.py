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
- FLAG FIELDS (Robb, 2026-12-03 01:38): a flag is stored as its OWN
  component (field) in the AQL record string — one delimited field
  in the pinned wire format (` | ` separator) holding the single
  letter and nothing else. Flags never ride inside a text field:
  a text status either smears meaning across a prose field
  (unparseable positionally, and prose fields cannot carry the
  separator) or needs escaping, which the wire format forbids.
  A flag field is positionally parseable, exactly one letter wide,
  and validates against flag-index.acl by lookup. Lifecycle records
  carry, as dedicated fields between the value and the origin:
  flag G (Promotion — the record of a version promoted through
  boot camp) and flag S on promotion appends; flag F (Demotion —
  the record of a version demoted, tripwire/audit-verified) and
  flag S on demotion appends; flag S alone on restore appends.
  Pre-flag-field records embedded `serving=S` in the value field;
  the fold below still reads that legacy form, but nothing new is
  written in it.
- SERVING FLAG (flag S in flag-index.acl): the serving version of a
  tool/rule-set is marked by the flag on its index record — exactly
  ONE serving flag per ID at any time. The wrench owns moving it:
  a supersede append carries supersedes=<old> in the value field
  and the S flag field in the same write, retiring the old claim
  by citation. A demotion record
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
SERVING_FLAG = "S00"    # flag-index.acl: S00 Serving - index
PROMOTION_FLAG = "G00"  # flag-index.acl: G00 Promotion (2026-12-03)
DEMOTION_FLAG = "F00"   # flag-index.acl: F00 Demotion (2026-12-03)
# Flag form v2 (2026-12-03): LETTER + 2-digit counter. The legacy
# bare letters below are read-only compatibility for historical
# records; nothing new is written in bare form.
LEGACY_SERVING = "S"
RETIRE_BIT_FIELD = 4  # position of the retirement bit in a record


def flag_fields_of(fields):
    """Dedicated flag fields of a split record line, across layouts:
    bit-form (SLOT|NAME|CLASS|VALUE|BIT|flags..|ORIGIN|TS) and the
    legacy no-bit form (flags at position 4)."""
    if len(fields) >= 7 and fields[RETIRE_BIT_FIELD] in ("0", "1"):
        return fields[5:-2]
    if len(fields) > 6:
        return fields[4:-2]
    return []


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pin_for(rule_set, version, rules):
    serialized = json.dumps(rules, sort_keys=True,
                            separators=(",", ":"))
    h = hashlib.sha256(serialized.encode()).hexdigest()[:16]
    return f"{rule_set}@{version}:{h}", h


# ------------------------------------------------------- individual rules
# RULE LINES (tool-RULE construction, DESIGN-2026-12-03 S3): when a
# ruleset version is appended (register / supersede, and the one-time
# backfill_rules action for versions registered before this form
# existed), the wrench MECHANICALLY appends one delta RULE line per
# added or changed rule and one per removed rule, under fresh IDX
# slots. Unchanged rules mint no lines. There is no separate
# rule-authoring interface: authors deliver only the ruleset, exactly
# as before, and a RULE line can only ever be written as part of a
# ruleset filing. Local rule IDs are never reused within a ruleset.
# Citation form: RULESET:00000001:R-002@<ruleset-version>:<rulehash16>
# where rulehash16 hashes the canonically serialized individual rule
# object (same serialization discipline as the set pin).

RULE_CITATION_RE = re.compile(
    r"^(RULESET:[0-9A-F]{8}):(R-\d+)@(\d+):([0-9a-f]{16})$")


def rule_hash(rule):
    serialized = json.dumps(rule, sort_keys=True,
                            separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


def rule_delta(rule_set, version, new_rules, prior_rules,
               prior_version):
    """Delta lines for one ruleset version: (name, value) per added
    or changed rule (vs the prior version's archive) and per removed
    rule. Unchanged rules produce no line."""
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
                        f"{rule_set}:{local} state=removed "
                        f"version={version}"))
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


def serving_state(acl_text, rule_set):
    """Fold the set's records in order. Returns (versions, claim,
    conflict): claim = the version holding the active serving flag;
    a record retires a claim only by citing supersedes=<version>;
    a serving record that does not retire the standing claim first
    is a second active claim -> conflict."""
    versions = set()
    claim = None
    conflict = False
    retired = False
    for line in acl_text.splitlines():
        if rule_set not in line or "|" not in line:
            continue
        fields = [f.strip() for f in line.split("|")]
        if len(fields) >= 3 and fields[2] == "RULE":
            # Delta RULE lines (DESIGN-2026-12-03 S3) carry their own
            # supersedes=<prior rule version> token; they hold no
            # serving semantics and must never move the set's claim.
            continue
        ver = re.search(r"version=(\d+)", line)
        sup = re.search(r"supersedes=(\d+)", line)
        restore = re.search(r"restore v(\d+)", line)
        if ver:
            versions.add(int(ver.group(1)))
        if sup and claim == int(sup.group(1)):
            claim = None
        flag_fields = flag_fields_of(fields)
        bit = fields[RETIRE_BIT_FIELD] if len(fields) >= 7 and \
            fields[RETIRE_BIT_FIELD] in ("0", "1") else "0"
        if bit == "1" and " retired" in line:
            retired = True
            claim = None
        if SERVING_FLAG in flag_fields or LEGACY_SERVING in \
                flag_fields or f"serving={SERVING_FLAG}" in line \
                or f"serving={LEGACY_SERVING}" in line:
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
    """Resolve an individual-rule citation
    (RULESET:<hex>:R-nnn@<version>:<rulehash16>) against the
    per-version ruleset archives. Returns 'active', 'retired', or
    'unknown'; None if key is not a rule citation. Active iff the
    cited (version, hash) pair matches the rule object in that
    version's archive; a citation under an older version stays
    resolvable for history after later versions change or remove
    the rule; a hash matching no version of the rule resolves
    'unknown' — a defect, failed loud by the caller, never a
    silent miss (DESIGN-2026-12-03 S3.4)."""
    m = RULE_CITATION_RE.match(key or "")
    if not m:
        return None
    rule_set, local, version, h = (m.group(1), m.group(2),
                                   int(m.group(3)), m.group(4))
    _v, _c, _x, retired = serving_state(acl_text, rule_set)
    archive_dir = None
    if index_dir:
        archive_dir = os.path.join(index_dir, "system",
                                   "ruleset-archive")
    pair_match = False
    if archive_dir and os.path.isdir(archive_dir):
        prefix = rule_set.replace(":", "_") + "@v"
        for fname in sorted(os.listdir(archive_dir)):
            if not (fname.startswith(prefix)
                    and fname.endswith(".json")):
                continue
            try:
                with open(os.path.join(archive_dir, fname)) as f:
                    data = json.load(f)
            except Exception:
                continue
            if data.get("rule_set") != rule_set:
                continue
            for rule in data.get("rules") or []:
                if rule.get("rule_id") == local \
                        and rule_hash(rule) == h \
                        and data.get("version") == version:
                    pair_match = True
    if pair_match:
        return "retired" if retired else "active"
    return "unknown"


def citation_status(acl_text, key, index_dir=None):
    """Resolve a citation against the parameter index: 'retired',
    'active', or 'unknown'. A citation of a retired entry resolves
    (history stays citable) but is marked retired so new work fails
    loud. Key is an IDX slot, a RULESET id, a TOOL id, or an
    individual-rule citation (DESIGN-2026-12-03 S3)."""
    rule_status = rule_citation_status(acl_text, key, index_dir)
    if rule_status is not None:
        return rule_status
    found = False
    for line in acl_text.splitlines():
        if "|" not in line:
            continue
        fields = [f.strip() for f in line.split("|")]
        if fields[0] == key:
            found = True
            if len(fields) >= 7 and fields[RETIRE_BIT_FIELD] == "1":
                return "retired"
        if key in line and " retired" in line and \
                fields[2] in ("RETIRE", "RULESET", "TOOLDEF"):
            return "retired"
        if key in line:
            found = True
    if key.startswith(("RULESET:", "TOOL:")):
        _v, _c, _x, retired = serving_state(acl_text, key)
        if retired:
            return "retired"
    return "active" if found else "unknown"


# ---------------------------------------------------------- tool records
# AUTHORING INTERFACE (settled 2026-12-03 01:30): an authoring
# deliverable for a new tool is an INDEX-FORMAT RECORD, not a build.
# The wrench is the format's enforcement point: it validates the
# record on arrival — schema complete, compilable from its own
# metadata, references in ID form, version discipline correct, and
# the presence spec validated HERE (the Nov 29 failure class was
# malformed presence blocks discovered at the boot-camp gate) — and
# refuses a malformed record back to the author with named defects,
# before any lane spends anything on it.

RECORD_KINDS = {"file", "directory", "log", "shared_entry",
                "external_object", "cron_step", "hook"}
RECORD_TEARDOWNS = {"remove", "archive", "leave-inert", "sever"}
RECORD_REBUILDS = {"payload", "none", "re-register"}
RECORD_STATE_CLASSES = {"rides_along", "archive_only", "disposable"}
ID_FORM = re.compile(r"^(CMP|ACT|TOOL|IDX|RULESET):[0-9A-F]{8}$")


def validate_record(record, acl_text=""):
    """Returns a list of named defects (empty = valid)."""
    defects = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    for field in ("tool_id", "name", "engine", "presence",
                  "battery_cases"):
        if not record.get(field):
            defects.append(f"missing/empty field: {field}")
    tid = record.get("tool_id") or ""
    if tid and not ID_FORM.match(tid):
        defects.append(f"tool_id {tid!r} is not an ID-form reference")
    eng = record.get("engine") or {}
    if eng.get("kind") == "metadata":
        if not eng.get("ref"):
            defects.append("engine kind=metadata requires an engine "
                           "ref (the known engine it compiles)")
    elif eng.get("kind") == "payload":
        pin = eng.get("pin") or ""
        if not re.fullmatch(r"[0-9a-f]{64}", pin):
            defects.append("engine kind=payload requires a sha256 "
                           "pin of the engine payload")
    elif eng:
        defects.append(f"engine kind {eng.get('kind')!r} unknown "
                       "(metadata|payload)")
    for dep in record.get("dependencies") or []:
        if not ID_FORM.match(str(dep)):
            defects.append(f"dependency {dep!r} is not an ID-form "
                           "reference (reference by ID, never name)")
    pres = record.get("presence") or {}
    arts = pres.get("artifacts")
    if not isinstance(arts, list) or not arts:
        defects.append("presence.artifacts missing/empty")
    else:
        seen = set()
        for a in arts:
            aid = a.get("id")
            if not aid or aid in seen:
                defects.append(f"presence artifact id missing/dup: "
                               f"{aid}")
            seen.add(aid)
            if a.get("kind") not in RECORD_KINDS:
                defects.append(f"{aid}: kind {a.get('kind')!r} "
                               "invalid")
            if a.get("teardown") not in RECORD_TEARDOWNS:
                defects.append(f"{aid}: teardown "
                               f"{a.get('teardown')!r} invalid")
            rb = a.get("rebuild")
            if not isinstance(rb, dict) or \
                    rb.get("method") not in RECORD_REBUILDS:
                defects.append(f"{aid}: rebuild.method invalid "
                               "(must be an object with a method)")
            if a.get("state_class", "disposable") not in \
                    RECORD_STATE_CLASSES:
                defects.append(f"{aid}: state_class "
                               f"{a.get('state_class')!r} invalid")
            if not a.get("path"):
                defects.append(f"{aid}: path missing")
            if a.get("teardown") == "archive" and \
                    not a.get("archive_to"):
                defects.append(f"{aid}: teardown=archive requires "
                               "archive_to")
            if a.get("own") and a.get("teardown") == "leave-inert" \
                    and a.get("kind") not in ("shared_entry",
                                              "external_object"):
                defects.append(f"{aid}: owned artifact cannot be "
                               "leave-inert")
    cases = record.get("battery_cases")
    if isinstance(cases, list):
        if not cases:
            defects.append("battery_cases empty: a record that "
                           "cannot be tested cannot compile")
        for c in cases:
            if not (isinstance(c, dict) and c.get("name")):
                defects.append("battery case without a name")
    if "retirement_bit" in record and \
            record["retirement_bit"] not in (0, 1, "0", "1"):
        defects.append(f"retirement_bit {record['retirement_bit']!r} "
                       "invalid (one character: 0 active / 1 retired)")
    if tid and acl_text:
        versions, claim, conflict, _ret = serving_state(acl_text, tid)
        want = (max(versions) + 1) if versions else 1
        given = record.get("version", want)
        if given != want:
            defects.append(f"version discipline: record declares "
                           f"v{given} but the next version under "
                           f"{tid} is v{want}")
    return defects


def process(request, index_dir, tool_dir):
    action = request.get("action")
    if action not in ("register", "supersede", "demote",
                      "restore", "retire", "backfill_rules"):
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
    if isinstance(request.get("record"), dict):
        acl_path = os.path.join(index_dir, "system",
                                "param-index.acl")
        with open(acl_path) as f:
            acl = f.read()
        slots = [ln.split("|")[0].strip() for ln in
                 acl.splitlines() if ln.startswith("IDX:")]
        slot = f"IDX:{max(int(x.split(':')[1], 16) for x in slots) + 1:08X}"

        record = request["record"]
        defects = validate_record(record, acl)
        if defects:
            return {"outcome": "REFUSED",
                    "reason": "record validation failed: "
                              + "; ".join(defects),
                    "defects": defects,
                    "rule_set": record.get("tool_id")}
        tid = record["tool_id"]
        versions, claim, conflict, _ret = serving_state(acl, tid)
        if conflict:
            return refuse(f"DEFECT: two active serving flags on "
                          f"{tid}", request)
        if action == "register" and versions:
            return refuse(f"{tid} already has versions "
                          f"{sorted(versions)}; use supersede",
                          request)
        if action == "supersede" and not versions:
            return refuse(f"cannot supersede {tid}: no registered "
                          "version exists", request)
        if action == "retire":
            if not versions:
                return refuse(f"cannot retire {tid}: no registered "
                              "version exists", request)
            if _ret:
                return refuse(f"{tid} is already retired; retired "
                              "IDs stay retired and are never "
                              "recycled", request)
            line = " | ".join(
                [slot, f"TOOLDEF_{tid.split(':')[-1]}", "TOOLDEF",
                 f"{tid} retired retires={claim}", "1",
                 f"{request['filing_id']} via the-wrench",
                 now()]) + "\n"
            with open(acl_path, "a") as f:
                f.write(line)
            log_shape_a(tool_dir, {
                "actor": "the-wrench", "event": "index_append",
                "action": "retire", "tool_id": tid, "slot": slot,
                "cites_episode": request["cites_episode"],
                "filing_id": request["filing_id"]})
            return {"outcome": "WRITTEN", "action": "retire",
                    "tool_id": tid, "slot": slot}
        if action not in ("register", "supersede"):
            return refuse(f"action {action} does not apply to a "
                          "tool record", request)
        version = (max(versions) + 1) if versions else 1
        serialized = json.dumps(record, sort_keys=True,
                                separators=(",", ":"))
        h = hashlib.sha256(serialized.encode()).hexdigest()[:16]
        pin = f"{tid}@{version}:{h}"
        tdir = os.path.join(index_dir, "system", "tool-archive")
        os.makedirs(tdir, exist_ok=True)
        tpath = os.path.join(
            tdir, f"{tid.replace(':', '_')}@v{version}.json")
        if os.path.exists(tpath):
            return refuse(f"archive for {tid}@v{version} already "
                          "exists", request)
        with open(tpath, "w") as f:
            json.dump({"tool_id": tid, "version": version,
                       "pin": pin, "record": record,
                       "cites_episode": request["cites_episode"],
                       "filing_id": request["filing_id"],
                       "written_at": now()}, f, indent=1)
        extra = "" if not versions else f" supersedes={claim}"
        line = " | ".join(
            [slot, f"TOOLDEF_{tid.split(':')[-1]}", "TOOLDEF",
             f"{tid} version={version} pin={pin}{extra}", "0",
             PROMOTION_FLAG, SERVING_FLAG,
             f"{request['filing_id']} via the-wrench", now()]) + "\n"
        with open(acl_path, "a") as f:
            f.write(line)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": action, "tool_id": tid, "version": version,
            "pin": pin, "slot": slot,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": action,
                "tool_id": tid, "version": version, "pin": pin,
                "slot": slot, "archive": tpath}


    if action == "retire" and request.get("slot"):
        acl_path0 = os.path.join(index_dir, "system",
                                 "param-index.acl")
        with open(acl_path0) as f:
            acl0 = f.read()
        target = request["slot"]
        if citation_status(acl0, target) == "unknown":
            return refuse(f"cannot retire {target}: no such entry "
                          "in the parameter index", request)
        if citation_status(acl0, target) == "retired":
            return refuse(f"{target} is already retired; retired "
                          "entries stay retired and are never "
                          "recycled", request)
        slots0 = [ln.split("|")[0].strip() for ln in
                  acl0.splitlines() if ln.startswith("IDX:")]
        slot0 = f"IDX:{max(int(x.split(':')[1], 16) for x in slots0) + 1:08X}"
        line = " | ".join(
            [slot0, f"RETIRE_{target.split(':')[-1]}", "RETIRE",
             f"{target} retired", "1",
             f"{request['filing_id']} via the-wrench", now()]) + "\n"
        with open(acl_path0, "a") as f:
            f.write(line)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": "retire", "slot": slot0, "retires": target,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": "retire",
                "retires": target, "slot": slot0}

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

    versions, claim, conflict, retired = serving_state(acl, rule_set)
    if conflict:
        return refuse(f"DEFECT: two active serving flags "
                      f"(flag {SERVING_FLAG}) on {rule_set}; the "
                      "wrench refuses to write over a broken "
                      "invariant — surface and repair the index "
                      "state first", request)
    if retired:
        return refuse(f"{rule_set} is retired; retired IDs stay "
                      "retired, stay citable, and are never "
                      "recycled -- file a new ID", request)
    if versions and claim is None and action != "restore":
        return refuse(f"DEFECT: {rule_set} has versions "
                      f"{sorted(versions)} but no serving flag; the "
                      "wrench refuses until the state is repaired "
                      "(a restore append is the repair path)",
                      request)

    if retired:
        return refuse(f"{rule_set} is retired; retired IDs stay "
                      "retired, stay citable, and are never "
                      "recycled -- file a new ID", request)

    with open(aql_path) as f:
        aql = json.load(f)


    def archive_path(version):
        return os.path.join(
            archive_dir,
            f"{rule_set.replace(':', '_')}@v{version}.json")

    def append_record(value, origin, flags=(), bit="0"):
        if bit not in ("0", "1"):
            raise ValueError("retirement bit must be 0 or 1")
        parts = [slot, name, "RULESET", value, bit, *flags,
                 f"{origin} via the-wrench", now()]
        line = " | ".join(parts) + "\n"
        with open(acl_path, "a") as f:
            f.write(line)
        return line

    def append_rule_delta(version, new_rules, prior_rules,
                          prior_version):
        """Append the delta RULE lines (DESIGN-2026-12-03 S3.3) for
        a ruleset version just appended at `slot`; RULE lines take
        the fresh slots immediately after it. Returns the count."""
        lines = rule_delta(rule_set, version, new_rules, prior_rules,
                           prior_version)
        for i, (rname, value) in enumerate(lines):
            rslot = f"IDX:{next_slot + 1 + i:08X}"
            parts = [rslot, rname, "RULE", value, "0",
                     f"{request['filing_id']} via the-wrench", now()]
            with open(acl_path, "a") as f:
                f.write(" | ".join(parts) + "\n")
        return len(lines)

    if action == "retire":
        append_record(f"{rule_set} retired retires={claim}",
                      request["filing_id"], flags=(), bit="1")
        if (aql.get("classifier") or {}).get("rule_set") == rule_set:
            aql["classifier"]["retired"] = True
            with open(aql_path, "w") as f:
                json.dump(aql, f, indent=1)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": "retire", "rule_set": rule_set, "slot": slot,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": "retire",
                "rule_set": rule_set, "slot": slot}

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
            f"{rule_set} restore v{good} pin={restored['pin']}",
            request["filing_id"], flags=(SERVING_FLAG,))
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
            f"pin={restored['pin']} supersedes={bad}",
            request["filing_id"],
            flags=(DEMOTION_FLAG, SERVING_FLAG))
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

    if action == "backfill_rules":
        # One-time registration of the delta RULE lines for a ruleset
        # version appended before the RULE form existed
        # (DESIGN-2026-12-03 S6 step 2). Refuses if the version has
        # no archive or already carries RULE lines.
        target = request.get("version")
        if target is None or not os.path.exists(
                archive_path(target)):
            return refuse(f"backfill target v{target} has no "
                          "archived ruleset version to register",
                          request)
        with open(archive_path(target)) as f:
            target_rules = (json.load(f).get("rules") or [])
        already = [ln for ln in acl.splitlines()
                   if " | RULE | " in ln
                   and f"{rule_set}:" in ln
                   and f"version={target}" in ln]
        if already:
            return refuse(f"RULE lines for {rule_set} v{target} "
                          "already exist; backfill is one-time",
                          request)
        prior_rules, prior_version = [], None
        if target > 1 and os.path.exists(archive_path(target - 1)):
            with open(archive_path(target - 1)) as f:
                prior_rules = (json.load(f).get("rules") or [])
            prior_version = target - 1
        count = append_rule_delta(target, target_rules, prior_rules,
                                  prior_version)
        log_shape_a(tool_dir, {
            "actor": "the-wrench", "event": "index_append",
            "action": "backfill_rules", "rule_set": rule_set,
            "version": target, "rule_lines": count, "slot": slot,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]})
        return {"outcome": "WRITTEN", "action": "backfill_rules",
                "rule_set": rule_set, "version": target,
                "rule_lines": count, "slot": slot}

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
        value_extra = ""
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
        value_extra = f" supersedes={claim}"

    pin, h = pin_for(rule_set, version, rules)
    os.makedirs(archive_dir, exist_ok=True)
    if os.path.exists(archive_path(version)):
        return refuse(f"archive for {rule_set}@v{version} already "
                      "exists; versions are never overwritten",
                      request)
    prior_rules, prior_version = [], None
    if action == "supersede" and claim is not None \
            and os.path.exists(archive_path(claim)):
        with open(archive_path(claim)) as f:
            prior_rules = (json.load(f).get("rules") or [])
        prior_version = claim
    with open(archive_path(version), "w") as f:
        json.dump({"rule_set": rule_set, "version": version,
                   "pin": pin, "rules": rules,
                   "cites_episode": request["cites_episode"],
                   "filing_id": request["filing_id"],
                   "intended_difference":
                       request.get("intended_difference"),
                   "written_at": now()}, f, indent=1)
    append_record(f"{rule_set} version={version} rules={len(rules)} "
                  f"pin={pin}{value_extra}", request["filing_id"],
                  flags=(PROMOTION_FLAG, SERVING_FLAG))
    rule_lines = append_rule_delta(version, rules, prior_rules,
                                   prior_version)
    aql["classifier"] = {"rule_set": rule_set, "version": version,
                         "pin": pin, "rules": rules,
                         "serving_flag": SERVING_FLAG}
    with open(aql_path, "w") as f:
        json.dump(aql, f, indent=1)
    log_shape_a(tool_dir, {
        "actor": "the-wrench", "event": "index_append",
        "action": action, "rule_set": rule_set, "version": version,
        "pin": pin, "slot": slot, "rule_lines": rule_lines,
        "cites_episode": request["cites_episode"],
        "filing_id": request["filing_id"]})
    return {"outcome": "WRITTEN", "action": action,
            "rule_set": rule_set, "version": version, "pin": pin,
            "slot": slot, "rule_lines": rule_lines,
            "archive": archive_path(version)}


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: wrench.py <registration-request.json> | "
              "--validate-record <record.json> | "
              "--citation-status <IDX:slot|RULESET:id|TOOL:id|"
              "RULESET:id:R-nnn@ver:hash>")
        return 2
    if argv[1] == "--citation-status":
        index_dir = os.environ.get("WRENCH_INDEX_DIR",
                                   DEFAULT_INDEX_DIR)
        acl_p = os.path.join(index_dir, "system", "param-index.acl")
        with open(acl_p) as f:
            status = citation_status(f.read(), argv[2], index_dir)
        print(json.dumps({"key": argv[2], "status": status}))
        if status == "retired":
            print(f"RETIRED: {argv[2]} is retired in the parameter "
                  "index -- citable for history, refused for new "
                  "work", file=sys.stderr)
            return 1
        if status == "unknown" and RULE_CITATION_RE.match(argv[2]):
            print(f"DEFECT: {argv[2]} matches no archived version "
                  "of that rule (version/hash pair unresolvable) "
                  "-- failing loud, never a silent miss",
                  file=sys.stderr)
        return 0 if status == "active" else 2
    if argv[1] == "--validate-record":
        with open(argv[2]) as f:
            record = json.load(f)
        acl_text = ""
        acl_p = os.path.join(
            os.environ.get("WRENCH_INDEX_DIR", DEFAULT_INDEX_DIR),
            "system", "param-index.acl")
        if os.path.exists(acl_p):
            with open(acl_p) as f:
                acl_text = f.read()
        defects = validate_record(record, acl_text)
        print(json.dumps({"outcome": "VALID" if not defects
                                     else "REFUSED",
                          "defects": defects}, indent=1))
        return 0 if not defects else 1
    with open(argv[1]) as f:
        request = json.load(f)
    index_dir = os.environ.get("WRENCH_INDEX_DIR", DEFAULT_INDEX_DIR)
    tool_dir = os.path.dirname(os.path.abspath(__file__))
    result = process(request, index_dir, tool_dir)
    print(json.dumps(result, indent=1))
    return 0 if result["outcome"] == "WRITTEN" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
