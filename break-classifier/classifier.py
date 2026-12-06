#!/usr/bin/env python3
"""Deterministic break classifier (2026-12-03 01:19, Robb: "Can we
have a non agent determine what's wrong with it?").

Diagnosis is a TOOL, not an agent and not the maintenance actor. This
classifier sits between the break manifest and any agent:

  inputs : the break manifest, the component's promotion fingerprint
           record (carried in manifest evidence), and the log/state
           evidence the maintenance actor fetched via the Journalist
           (the actor fetches; the classifier only reasons over data —
           no model calls, no I/O beyond its rules table).
  output : a DIAGNOSIS RECORD {classification, sub_cause,
           deciding_evidence[], rule_ids[], rule_citations[],
           conflicts[], serving_buid}. rule_citations[] carries the
           fully-qualified individual-rule citation per deciding
           rule (RULESET:<id>:R-nnn@<ruleset-version>:<rulehash16>,
           tool-RULE construction DESIGN-2026-12-03 S3) alongside
           the set pin; serving_buid cites the exact promoted build
           (BUID, DESIGN S4) when the manifest's promotion
           fingerprint record carries one, else null.

Determinations (rules.json, versioned): OPERATIONAL sub-classes,
ENVIRONMENT CHANGED (fingerprint comparison), BAD INPUT, EXTERNAL,
NO FAULT. It must NOT guess: no rule matches -> UNKNOWN; two
substantive rules match with conflicting classes -> UNKNOWN, both
cited. Fallback determinations (service_down by exclusion, NO FAULT)
are not substantive and never conflict. Only UNKNOWN (and the
repair/replace proposal for a confirmed CODE BUG) wakes the
evaluator agent; confirmed operational classes go straight to the
maintenance actor's granted repairs.

Learning loop: every UNKNOWN the evaluator resolves becomes a
proposed new rule, filed through the pipeline (the actor files rule
proposals; this table is versioned data and is never edited in place
by the actor or the evaluator).

Standalone use:
  classifier.py --manifest M.json --journalist J.json
      (J.json = {"daemons": <envelope>, ...} as fetched via the
      Journalist; pid probes cannot run standalone — a lock whose
      holder liveness cannot be probed does not pass the staleness
      test standalone and is reported in deciding_evidence)
"""
import argparse
import hashlib
import json
import os
import re
import sys

RE_PERMISSION = re.compile(
    r"permissionerror|permission denied|operation not permitted|"
    r"traversal|not traversable|access denied", re.I)
RE_REFUSAL = re.compile(
    r"invalid (parameter|argument|value|input)|must be|expected "
    r".{0,40}got|violates rule|unknown (parameter|argument|option)|"
    r"unrecognized arguments", re.I)
RE_CAPABILITY = re.compile(
    r"not implemented|notimplementederror|unsupported (operation|"
    r"command)|no such (capability|command|view)|command not "
    r"supported", re.I)
RE_MISSING_TRIGGER = re.compile(
    r"trigger (was )?never (wired|installed|scheduled)|"
    r"no recurrence (mechanism|trigger)|missing[- ]trigger|"
    r"recurrence trigger (is )?(absent|missing|never)|"
    r"trigger (is )?(absent|unwired)", re.I)
RE_LAUNCH_ENV_SCRUBBED = re.compile(
    r"environment is scrubbed|scrubbed of proxy|"
    r"proxy vars?[^.]{0,80}scrubbed|launch environment[^.]{0,60}"
    r"(scrubbed|missing|absent)", re.I)
RE_LAUNCH_ENV_CONFIG_FIX = re.compile(
    r"fill\w* proxy vars? from (machine config|recorded)|"
    r"proxy vars? from recorded (machine )?configuration|"
    r"_env_with_proxy", re.I)
RE_BOOTCAMP_REJECT = re.compile(
    r"boot ?camp gate reject|boot camp rejection", re.I)
RE_GATE_REASON = re.compile(
    r"gate_(manifest|terminable|fingerprint|secrets|launchers)|"
    r"born-terminable|gate failure|REJECTED|FAILED", re.I)
RE_TRACEBACK = re.compile(r"Traceback \(most recent call last\)", re.I)
RE_CODE_ERR = re.compile(
    r"\b(NameError|TypeError|AttributeError|SyntaxError|KeyError|"
    r"IndexError|AssertionError|ValueError)\b")

RULES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "rules.compiled.json")


def load_rules(path=RULES_PATH):
    """Rules are COMPILED from the parameter index at build time
    (compiled-from stamp inside rules.compiled.json). The tool never
    reads the index at runtime and carries no hand-edited copy."""
    with open(path) as f:
        compiled = json.load(f)
    return {"version": compiled["stamp"]["version"],
            "pin": compiled["stamp"]["pin"],
            "rule_set": compiled["stamp"]["rule_set"],
            "rules": compiled["rules"]}


def rule_citations(rules, by_id, rule_ids):
    """Fully-qualified citation per deciding rule:
    RULESET:<id>:R-nnn@<ruleset-version>:<rulehash16>, the hash
    being sha256 of the canonically serialized individual rule
    object (DESIGN-2026-12-03 S3.2) — the same objects the wrench
    registered as delta RULE lines, so a diagnosis citation
    resolves against the parameter index archives."""
    out = []
    for rid in rule_ids:
        rule = by_id.get(rid)
        if rule is None:
            continue
        serialized = json.dumps(rule, sort_keys=True,
                                separators=(",", ":"))
        h = hashlib.sha256(serialized.encode()).hexdigest()[:16]
        out.append(f"{rules['rule_set']}:{rid}@{rules['version']}:{h}")
    return out


def _fp_verdict(ev):
    fp = ev.get("fingerprint") or {}
    prom, live = fp.get("promotion") or {}, fp.get("live") or {}
    if not prom or not live:
        return None, []
    if prom.get("component_hash") != live.get("component_hash"):
        return "component-changed", []
    diff = [k for k in ("dependencies", "modes", "format_versions")
            if prom.get(k) != live.get(k)]
    return ("env-changed", diff) if diff else ("identical", [])


def classify(manifest, jdata, pid_alive=None, exclude_sub=None,
             rules=None):
    """pid_alive: callable(pid)->bool, or None (lock test then fails
    closed — reported, never assumed). exclude_sub: operational
    sub-causes already tried (attempt discipline)."""
    rules = rules or load_rules()
    by_id = {r["rule_id"]: r for r in rules["rules"]}
    ev = manifest.get("evidence", {}) or {}
    serving_buid = ((ev.get("fingerprint") or {}).get("promotion")
                    or {}).get("buid")
    signals = set(manifest.get("signals", []) or [])
    lines = [str(x) for x in ev.get("log_lines", [])]
    blob = "\n".join(lines)
    subj = manifest.get("subject", {}) or {}
    unit = subj.get("unit")
    exclude_sub = exclude_sub or set()

    denv = (jdata or {}).get("daemons") or {}
    row = None
    for r in denv.get("rows", []):
        if r.get("unit") == unit or r.get("daemon") == subj.get(
                "daemon"):
            row = r
            break
    subject_healthy = bool(row and row.get("alive") is True
                           and row.get("unit_state") == "active")
    others_ok = all(r.get("alive") is not False
                    for r in denv.get("rows", []) if r is not row)

    matches = []  # (rule_id, classification, sub_cause, evidence)

    def add(rid, evidence):
        r = by_id[rid]
        if r.get("sub_cause") in exclude_sub:
            return
        matches.append((rid, r["class"], r.get("sub_cause"),
                        evidence))

    perm_lines = [ln for ln in lines if RE_PERMISSION.search(ln)]
    refusal = [ln for ln in lines if RE_REFUSAL.search(ln)]
    fp_verdict, fp_diff = _fp_verdict(ev)

    if refusal and not perm_lines:
        add("R-001", f"refusal line: {refusal[0].strip()[:200]}")
    if perm_lines:
        add("R-002", f"permission line: {perm_lines[0].strip()[:200]}")
    lock = ev.get("lock") or {}
    if lock.get("path"):
        pid, age, cad = (lock.get("holder_pid"), lock.get("age_s", 0),
                         lock.get("cadence_s", 0))
        if pid is not None and pid_alive:
            alive = pid_alive(pid)
        else:
            alive = ((jdata or {}).get("probes") or {}).get(
                "lock_holder_alive")
        if pid is not None and alive is False and cad and age > 2 * cad:
            add("R-003", f"lock holder pid {pid} dead, age {age}s "
                         f"> 2x cadence {cad}s")
    job = ev.get("job") or {}
    if "job_failed" in signals and job.get("command") \
            and job.get("deterministic") and job.get("inputs_unchanged"):
        add("R-004", f"deterministic job failed, inputs unchanged: "
                     f"{job['command'][:120]}")
    lf = ev.get("log_file") or {}
    if lf.get("path") and lf.get("threshold_bytes") \
            and lf.get("size_bytes", 0) > lf["threshold_bytes"]:
        add("R-005", f"log {lf['path']} {lf.get('size_bytes')}B > "
                     f"threshold {lf['threshold_bytes']}B")
    if (ev.get("missing_file") or {}).get("path"):
        add("R-006", f"required file missing: "
                     f"{ev['missing_file']['path']}")
    if (ev.get("disk") or {}).get("pct", 0) >= 90:
        add("R-007", f"disk {ev['disk'].get('mount')} at "
                     f"{ev['disk']['pct']}%")
    if fp_verdict == "env-changed":
        if "modes" in fp_diff or perm_lines:
            add("R-008", f"fingerprint diff {fp_diff}; component hash "
                         f"unchanged")
        else:
            add("R-009", f"fingerprint diff {fp_diff}; component hash "
                         f"unchanged")
    cap = [ln for ln in lines if RE_CAPABILITY.search(ln)]
    if cap:
        add("R-010", f"capability line: {cap[0].strip()[:200]}")
    trig = [ln for ln in lines if RE_MISSING_TRIGGER.search(ln)]
    if trig:
        add("R-015", f"missing-trigger line: {trig[0].strip()[:200]}")
    # R-016: launch-environment repair gap. The wider evidence text
    # (error summary, cause hint, background) is in scope for this
    # rule only: the gap is a property of the launch path, recorded
    # by the filer, not of the crash lines themselves. Both anchors
    # must hold — the launch environment is scrubbed of the values,
    # AND the recorded fix pattern takes values from recorded
    # machine configuration (a config application, no code change).
    wide = "\n".join([blob, str(ev.get("error_summary") or ""),
                      str(manifest.get("suspected_cause_hint") or ""),
                      str(manifest.get("background") or "")])
    grant_proposal = None
    if RE_LAUNCH_ENV_SCRUBBED.search(wide) \
            and RE_LAUNCH_ENV_CONFIG_FIX.search(wide):
        add("R-016", "launch environment scrubbed of proxy vars; "
                     "recorded fix fills them from machine "
                     "configuration; no Maintenance grant covers "
                     "launch-environment repair")
        comp = subj.get("component_id") or subj.get("tool") \
            or "unknown"
        tool = subj.get("tool") or comp
        launcher = "kick-runner" if "kick-runner" in wide \
            else "the subject's launcher"
        pattern = " (the _env_with_proxy pattern)" \
            if "_env_with_proxy" in wide else ""
        grant_proposal = {
            "work_type_id": "launch-environment repair",
            "holder": "ACT:0000001C",
            "function": f"fill proxy environment variables from "
                        f"recorded machine configuration into the "
                        f"{launcher} launch environment for "
                        f"{tool}{pattern}; values only from "
                        f"recorded machine configuration; no "
                        f"tool-code changes",
            "scope": f"{launcher} launch environment serving {comp}",
            "verification": manifest.get("close_condition") or
                "a run of the subject completes with exit 0"}
    # R-017: boot camp gate rejection. Both anchors must hold —
    # the break names a boot camp gate rejection (producer
    # bootcamp-watch, or the gate rejection stated in the wide
    # evidence text), AND the gate failure reasons ride in the
    # evidence (the original rejection record the watcher
    # attaches). The repair route is a rework job filed into the
    # toolshop backlog under grant GRT-015, never a direct fix.
    bootcamp_named = manifest.get("emitter_id") == "bootcamp-watch" \
        or RE_BOOTCAMP_REJECT.search(wide)
    reasons_present = "original rejection:" in wide.lower() \
        or RE_GATE_REASON.search(wide)
    if bootcamp_named and reasons_present:
        cand = subj.get("unit") or subj.get("component_id") \
            or subj.get("tool") or "unknown"
        add("R-017", f"boot camp gate rejection of {cand}; gate "
                     f"failure reasons in evidence; route is a "
                     f"rework job under grant GRT-015")
    dep = ev.get("dependency") or {}
    if dep.get("confirmed_down"):
        add("R-011", f"dependency {dep.get('name')} confirmed down "
                     f"by its own monitor")
    # NOTE: refusal does NOT suppress this rule. A refusal line plus a
    # traceback into the tool's own code is genuinely ambiguous
    # (validation layer vs downstream logic) — both rules match, the
    # classes conflict, and the classifier returns UNKNOWN rather
    # than guessing (2026-12-03 01:19 conflict rule).
    if RE_TRACEBACK.search(blob) and RE_CODE_ERR.search(blob) \
            and others_ok \
            and any(".py" in ln for ln in lines):
        add("R-012", "traceback into the subject's own code on valid "
                     "input; other daemons healthy")

    # Merge: ENVIRONMENT CHANGED + permissions is ONE determination
    # (restore the environment = the permissions repair), never a
    # conflict (canonical dispatcher break).
    classes = {(c, s) for _, c, s, _ in matches}
    env_perm = ("ENVIRONMENT_CHANGED", "permissions") in classes
    if env_perm:
        matches = [m for m in matches
                   if not (m[1] == "OPERATIONAL"
                           and m[2] == "permissions")]
        classes = {(c, s) for _, c, s, _ in matches}

    if len(classes) > 1:
        rids = [m[0] for m in matches]
        return {"classification": "UNKNOWN", "sub_cause": None,
                "deciding_evidence": [
                    f"CONFLICT {rid} -> {c}/{s}: {e}"
                    for rid, c, s, e in matches],
                "rule_ids": rids,
                "rule_citations": rule_citations(rules, by_id, rids),
                "conflicts": sorted(f"{c}/{s}" for c, s in classes),
                "rules_version": rules["version"],
                "rule_set_pin": rules.get("pin"),
                "serving_buid": serving_buid}
    if len(classes) == 1:
        (cls, sub), = classes
        rids = [m[0] for m in matches if (m[1], m[2]) == (cls, sub)]
        out = {"classification": cls, "sub_cause": sub,
               "deciding_evidence": [e for _, c, s, e in matches
                                     if (c, s) == (cls, sub)],
               "rule_ids": rids,
               "rule_citations": rule_citations(rules, by_id, rids),
               "conflicts": [],
               "rules_version": rules["version"],
               "rule_set_pin": rules.get("pin"),
               "serving_buid": serving_buid}
        if grant_proposal is not None and "R-016" in rids:
            out["grant_proposal"] = grant_proposal
        return out

    # Fallbacks (never substantive): NO FAULT when the subject is
    # healthy now; service_down by exclusion when it is down.
    if subject_healthy:
        return {"classification": "NO_FAULT", "sub_cause": None,
                "deciding_evidence": [
                    "subject alive + unit active in the daemons view; "
                    "no substantive rule matched — the break report "
                    "itself was wrong, or the fault cleared before "
                    "arrival"],
                "rule_ids": ["R-014"],
                "rule_citations": rule_citations(rules, by_id,
                                                 ["R-014"]),
                "conflicts": [],
                "rules_version": rules["version"],
                "rule_set_pin": rules.get("pin"),
                "serving_buid": serving_buid}
    down = (row is not None and row.get("alive") is False) or \
        ev.get("unit_state") in ("failed", "inactive", "activating")
    if down and "service_down" not in exclude_sub and signals & {
            "restart_churn", "continuity_silent", "freshness_stale",
            "error_pattern"}:
        return {"classification": "OPERATIONAL",
                "sub_cause": "service_down",
                "deciding_evidence": [
                    "unit down per Journalist/evidence; churn/silence "
                    "signals present; no substantive rule matched "
                    "(diagnosis of exclusion, operational only)"],
                "rule_ids": ["R-013"],
                "rule_citations": rule_citations(rules, by_id,
                                                 ["R-013"]),
                "conflicts": [],
                "rules_version": rules["version"],
                "rule_set_pin": rules.get("pin"),
                "serving_buid": serving_buid}
    return {"classification": "UNKNOWN", "sub_cause": None,
            "deciding_evidence": [
                "no rule matched; guessing is forbidden"],
            "rule_ids": [], "rule_citations": [], "conflicts": [],
            "rules_version": rules["version"],
            "rule_set_pin": rules.get("pin"),
            "serving_buid": serving_buid}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic break "
                                             "classifier.")
    ap.add_argument("--manifest")
    ap.add_argument("--stdin", action="store_true",
                    help="read {manifest, journalist} JSON from stdin "
                         "and print the diagnosis record")
    ap.add_argument("--journalist",
                    help="JSON file with the Journalist bundle "
                         "({'daemons': envelope, ...})")
    a = ap.parse_args(argv)
    if a.stdin:
        payload = json.load(sys.stdin)
        print(json.dumps(classify(payload.get("manifest") or {},
                                  payload.get("journalist") or {}),
                         indent=1))
        return 0
    if not a.manifest:
        ap.error("--manifest or --stdin required")
    with open(a.manifest) as f:
        manifest = json.load(f)
    jdata = {}
    if a.journalist:
        with open(a.journalist) as f:
            jdata = json.load(f)
    print(json.dumps(classify(manifest, jdata), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
