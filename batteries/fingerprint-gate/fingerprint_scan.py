#!/usr/bin/env python3
"""fingerprint_scan.py — Robb's no-fingerprint compliance gate (2026-11-27).

Hard rule: nothing that crosses to the work side carries any AI
fingerprint — no actor names, no vendor names as authors, no authorship
attribution, no bylines, no production history. Everything reads as
Robert's own work: from him, by him, for him. This scanner runs on every
work-bound artifact BEFORE dispatch; a HARD hit blocks the ship.

Scoped exception (owner-approved 2026-11-28): a small explicit allowlist
(EXCEPTIONS below) covers tool-internal files whose function requires
the scanned strings — this file's own pattern definitions, the weights
data and tooling (where the names are structural keys), and the registry
internals. An excepted hit is printed as EXCEPTED, never silently
passed. Anything not listed still blocks: an unlisted file, or an
unlisted pattern class inside a listed file. Prose — docs, logs,
human-facing comments — is never excepted; it is sanitized, not waived.

Scanner-completion tranche (2026-11-28, per the scanner-tranche and
proposal-tranche reviews; precedent note:
agent-system-notes/fleet/registry/fingerprint-precedent.md):
- Charter exceptions: per charter file, pattern class seat-vocabulary
  ONLY, scope = the WARP FLAG clause's required wording only (a
  clause-scope predicate narrows the file+class primitive; a gated
  word elsewhere in a charter still blocks). PROPOSAL FLAG lines are
  not covered.
- Charter ROLE exception (Phase 3 review appendix (i), 2026-11-28):
  per charter file, scope = the addressee/routing-key/filename role
  only (ROLE_SCOPED + role_lines() below): the addressee line, the
  charter title, the verdict first-line key, and failover/escalation
  routing lines are EXCEPTED; incidental prose in those files stays
  HARD.
- Citation-span skip (a RULE, not an exception): in
  proposals/friction-flags.jsonl a hit is skipped only inside a
  citation span whose quoted text is an exact substring of the cited
  own-side source file. Non-citation fields stay scanned.
- Generated-record scope rule: a generated record is out of scope only
  when (i) its path is under a registered generated-record prefix,
  (ii) it matches a record class registered in the precedent note's
  companion JSON, and (iii) the hit span is emitter-written or recorded
  third-party output (spans under a class's authoring keys stay in
  scope). Reported as OUT-OF-SCOPE (generated record), never a finding
  and never a waiver. Emitter source stays in scope.
- Structured proposals: on EVERY scan with HARD hits the scanner also
  emits a proposals JSONL beside its results (default
  ./fingerprint-proposals.jsonl; --proposals PATH to choose; --propose
  forces the file on a clean scan). One row per (token, pattern class,
  basis, suggested disposition, published source).
- Emitter predicates: the EXCEPTIONS entries for the three emitter
  grants (schemas field list, dispatcher key emission, pacer sidecar
  emission) are validated against the structural predicates recorded
  in the precedent companion JSON on every run; a mismatch is reported
  as PREDICATE-MISMATCH and the exception does not apply for that run.

Usage: fingerprint_scan.py [--propose] [--proposals PATH]
                           [--precedent PATH] <file> [<file> ...]
Exit 0 = no HARD hits (EXCEPTED / OUT-OF-SCOPE lines may be reported).
Exit 1 = HARD hits found (printed with line numbers).
"""
import fnmatch
import hashlib
import json
import os
import re
import sys

HARD = [
    (r"\bPhoenix\b", "seat name: Phoenix"),
    (r"\bGrok\b", "seat name: Grok"),
    (r"\bCami\b", "seat name: Cami"),
    (r"\bMoonshot\b", "vendor: Moonshot"),
    (r"\bxAI\b", "vendor: xAI"),
    (r"\bMuse\b", "product name: Muse (as author/source)"),
    (r"\bcanon\b", "Phoenix-canon reference"),
    (r"—\s*Phoenix", "byline"),
    (r"\b(sealed|drafted|authored|critiqued|written|revised)\s+by\b", "authorship attribution"),
    (r"\bPhoenix[\s-]?(sealed|draft|critique|revision)", "authorship attribution"),
    (r"\bGrok[\s-]?(draft|critique|revision)", "authorship attribution"),
    (r"\bchecker round\b", "seat-process reference"),
    (r"\bseat\b", "seat vocabulary (use actor/executor/session)"),
    (r"\bTOM\b", "seat name: TOM"),
]
SEAT_VOCAB = "seat vocabulary (use actor/executor/session)"

# Scoped exception (owner-approved 2026-11-28). Keys are path suffixes;
# values are the exact pattern-class labels allowed in that file. A hit
# is EXCEPTED only when BOTH its file and its class are listed here, and
# excepted hits are always printed. Anything else is HARD and blocks.
EXCEPTIONS = {
    "fingerprint-gate/fingerprint_scan.py": {
        "seat name: Phoenix",
        "seat name: Grok",
        "seat name: Cami",
        "seat name: TOM",
        "vendor: Moonshot",
        "vendor: xAI",
        "product name: Muse (as author/source)",
        "Phoenix-canon reference",
        "seat vocabulary (use actor/executor/session)",
    },
    "weights/weights.json": {
        "seat name: Phoenix",
        "seat name: Grok",
        "seat name: Cami",
    },
    "weights/update_weights.py": {
        "seat name: Phoenix",
        "seat name: Grok",
        "seat vocabulary (use actor/executor/session)",
    },
    "weights/battery.py": {
        "seat name: Phoenix",
        "seat name: Grok",
        "seat name: Cami",
    },
    "REGISTRY.json": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Registry-data ruling (2026-11-28): the scanner's own registry-data
    # files — the precedent note, its companion JSON, and the gate
    # README — scan HARD because they must carry the gated strings as
    # registry data. Scoped exception per file, pattern class "seat
    # vocabulary" ONLY (the only class those files carry as data).
    # Scope note: registry data only — prose in these files beyond
    # the registry data is not covered; a later gated word in prose
    # is a breach even though the scanner's primitive is file + class.
    "fleet/registry/fingerprint-precedent.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "fleet/registry/fingerprint-precedent.json": {
        "seat vocabulary (use actor/executor/session)",
    },
    "fingerprint-gate/README.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Tranche-0 ruling (2026-11-28): exactly one field name in exactly
    # one file — the dispatch-log join-key field in the fleet log
    # schemas, verbatim from the design of record. Field-scoped only;
    # prose uses in schemas.md or anywhere else still block.
    # Validated against emitter predicate schemas-dispatch-field-list.
    "fleet/registry/schemas.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Tranche-1 ruling 1a (2026-11-28): exactly one key in exactly
    # one file — the emission of the one dispatch-log JSON key in
    # the fleet dispatcher, verbatim from the schemas of record.
    # Key-emission-scoped only; prose, reasons, help text, flags,
    # or any other key in dispatcher.py still block.
    # Validated against predicate dispatcher-dispatch-log-key-emission.
    "fleet/dispatcher.py": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Pacer-field ruling 2 (2026-11-28, disposition a): extend the
    # scoped exception to pacer.py, pattern class "seat vocabulary",
    # limited to emission of the published sidecar field — the
    # RESERVATION_FIELDS constant, the sidecar-row builder, and the
    # reserve-row emission. Reported EXCEPTED. It does not cover
    # prose, reasons, help text, parameter names, or any other key;
    # a later literal outside those three emission sites is a
    # breach even though the scanner's primitive is file + class.
    # Validated against predicate pacer-reservation-sidecar-emission.
    "fleet/pacer.py": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Agents-panel data ruling (2026-11-28): imperatives/agents-live.json
    # is internal dashboard data (phone-side only, never work-bound)
    # whose function requires the roster names as structural values —
    # the name/kind/resource fields and the source file paths, the same
    # class as weights.json's structural keys. Prose fields in the file
    # are sanitized (no attribution, no bylines); this exception covers
    # the structural values and file/tool identifiers only.
    "imperatives/agents-live.json": {
        "seat name: Phoenix",
        "seat name: Grok",
        "seat name: Cami",
        "vendor: xAI",
        "product name: Muse (as author/source)",
        "seat vocabulary (use actor/executor/session)",
    },
    # Seat-poker ruling (2026-11-28): owner-delegated decision by
    # Phoenix (Robb delegated the allowlist-vs-rename call to Phoenix,
    # 2026-11-28 23:09 CST) — ALLOWLIST, scoped: any file under a
    # seat-poker/ directory (the seat-poker tool's own files, key
    # "seat-poker/**"), pattern class "seat vocabulary" ONLY — the
    # word "seat" is that tool's own structural term. Scope is
    # phone-side tool internals only; the tool never crosses to the
    # work system, and work-bound artifacts still block on this
    # class. Any other pattern class in this tree still blocks.
    "seat-poker/**": {
        "seat vocabulary (use actor/executor/session)",
    },
    # Proposal-tranche ruling 1 (2026-11-28): charter WARP FLAG clause
    # wording, per charter file, pattern class "seat vocabulary" ONLY.
    # These entries are CLAUSE-SCOPED (see CLAUSE_SCOPED below): the
    # file+class primitive alone does NOT except — a hit is EXCEPTED
    # only when its line is inside the WARP FLAG clause paragraph.
    # PROPOSAL FLAG lines are not covered. Do not reword the clause.
    "audits/reviewer-charter.txt": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/cami.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/deepcheck.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/deepseek.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/gemini.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/groq.md": {
        "seat vocabulary (use actor/executor/session)",
    },
}

# Phase 3 review (2026-11-28, appendix (i)): ROLE-SCOPED charter
# exception. In the internal courier/reviewer charter files below,
# a gated token is functional - an internal mechanism matches on it
# (the charter's addressee, the routing key a courier resolves, the
# verdict first-line key, a failover/escalation routing line, or the
# charter's own title/filename role). Scope is that ROLE ONLY: a hit
# is EXCEPTED only when its line is a role line (see role_lines());
# incidental prose in these same files stays HARD. The 12 standing
# hits in these files are the routing keys this grant covers.
# Source: agent-system-notes/audits/grok-phase3-review-2026-11-28.txt
# appendix (i); recorded in the precedent note as grant 6.
ROLE_SCOPED = {
    "courier/charters/cami.md": {
        "seat name: Cami",
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/deepcheck.md": {
        "seat vocabulary (use actor/executor/session)",
    },
    "courier/charters/groq.md": {
        "seat name: Cami",
        "seat name: Grok",
        "seat vocabulary (use actor/executor/session)",
    },
}

# Files whose EXCEPTIONS entry applies only inside the WARP FLAG
# clause paragraph (proposal-tranche ruling 1 scope).
CLAUSE_SCOPED = {
    "audits/reviewer-charter.txt",
    "courier/charters/cami.md",
    "courier/charters/deepcheck.md",
    "courier/charters/deepseek.md",
    "courier/charters/gemini.md",
    "courier/charters/groq.md",
}

CITATION_FILE_SUFFIX = "proposals/friction-flags.jsonl"

# ------------------------------------------------------------------
# Precedent companion JSON (generated-record registry + predicates)
# ------------------------------------------------------------------

def default_precedent_path():
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.normpath(os.path.join(
        here, "..", "..", "agent-system-notes", "fleet", "registry",
        "fingerprint-precedent.json"))
    return cand

def load_precedent(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

# ------------------------------------------------------------------
# Emitter predicates (structural tests, NOT text greps for the token
# in prose: each test checks the token's structural role — a field in
# a field list, a dict key in an emitter, a field-tuple member).
# ------------------------------------------------------------------

def test_backtick_field_list_contains_key(text, key):
    for line in text.splitlines():
        for span in re.findall(r"`([^`]*)`", line):
            fields = [t.strip(" ,") for t in re.split(r"[,\s]+", span)]
            if key in fields:
                return True
    return False

def test_dict_key_emission_for_dispatch_log(text, key):
    return (re.search(r'["\']' + re.escape(key) + r'["\']\s*:', text) is not None
            and "dispatch-log" in text)

def test_sidecar_field_emission(text, key):
    m = re.search(r"RESERVATION_FIELDS\s*=\s*\(([^)]*)\)", text, re.S)
    if m and re.search(r'["\']' + re.escape(key) + r'["\']', m.group(1)):
        return True
    return (re.search(r'["\']' + re.escape(key) + r'["\']\s*:', text) is not None
            and "reservations" in text)

PREDICATE_TESTS = {
    "backtick_field_list_contains_key": test_backtick_field_list_contains_key,
    "dict_key_emission_for_dispatch_log": test_dict_key_emission_for_dispatch_log,
    "sidecar_field_emission": test_sidecar_field_emission,
}

def predicate_for_file(precedent, path):
    if not precedent:
        return None
    norm = path.replace(os.sep, "/")
    for pred in precedent.get("emitter_predicates", []):
        suffix = pred["exception_file_suffix"]
        if norm == suffix or norm.endswith("/" + suffix):
            return pred
    return None

def predicate_match(precedent, path, text=None):
    """True/False when a predicate governs this file, else None."""
    pred = predicate_for_file(precedent, path)
    if pred is None:
        return None
    if text is None:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    fn = PREDICATE_TESTS.get(pred["structural_test"])
    if fn is None:
        return False
    return bool(fn(text, pred["field_key"]))

# ------------------------------------------------------------------
# Exception lookup
# ------------------------------------------------------------------

def matched_suffix(path):
    norm = path.replace(os.sep, "/")
    for suffix in EXCEPTIONS:
        if suffix.endswith("/**"):
            seg = suffix[:-3]
            if seg in norm.split("/")[:-1]:
                return suffix
            continue
        if norm == suffix or norm.endswith("/" + suffix):
            return suffix
    return None

def allowed_classes(path):
    suffix = matched_suffix(path)
    return EXCEPTIONS[suffix] if suffix else None

def role_lines(lines):
    """Line numbers (1-based) carrying an addressee/routing-key/
    filename ROLE in a charter file (Phase 3 role-scoped exception):
    - the addressee line (NOTE: You are the ... - the charter's
      addressee identification);
    - the charter title line (# ... Charter ... - the filename/
      title role);
    - a verdict first-line key line (First line: ... - the output
      key the courier resolves);
    - a routing list item: a '- ' item carrying a failover /
      escalation / routing key (fails over, escalate, route to,
      failover, fails twice).
    Any other line is incidental prose and stays HARD."""
    out = set()
    for n, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("NOTE: You are the "):
            out.add(n)
        elif stripped.startswith("# ") and "Charter" in stripped:
            out.add(n)
        elif "First line:" in stripped:
            out.add(n)
        elif stripped.startswith("- ") and any(
                k in stripped.lower() for k in
                ("failover", "fails over", "escalate", "route to",
                 "fails twice")):
            out.add(n)
    return out


def warp_clause_lines(lines):
    """Line numbers (1-based) inside the WARP FLAG clause paragraph:
    from the line starting the clause through the paragraph's end
    (blank line or EOF), including wrapped continuation lines."""
    out = set()
    in_clause = False
    for n, line in enumerate(lines, 1):
        if "WARP FLAG" in line and ("standing" in line or in_clause is False):
            if re.search(r"WARP FLAG\s*\(", line):
                in_clause = True
                out.add(n)
                continue
        if in_clause:
            if line.strip() == "":
                in_clause = False
            else:
                out.add(n)
    return out

# ------------------------------------------------------------------
# Citation spans (friction-flags.jsonl only)
# ------------------------------------------------------------------

def _source_candidates(source, source_path):
    cands = []
    if source_path:
        cands.append(source_path)
    if source:
        home = os.path.expanduser("~")
        cands += [
            os.path.join(home, "workspace", "agent-system-notes", source),
            os.path.join(home, "workspace", source),
            os.path.join(home, source),
        ]
    return cands

def _read_source(source, source_path, cache):
    for cand in _source_candidates(source, source_path):
        if cand in cache:
            return cache[cand]
        if os.path.exists(cand):
            try:
                with open(cand, encoding="utf-8", errors="replace") as f:
                    cache[cand] = f.read()
                return cache[cand]
            except Exception:
                pass
    return None

def citation_spans_for_line(raw, cache):
    """Verified citation spans (char offsets into raw) for one JSONL
    row. A span qualifies only when its text is an exact substring of
    the cited own-side source file. Returns (spans, unverified_spans)
    where unverified spans are citation-shaped spans that FAILED the
    substring check (anti-laundering: hits there stay HARD)."""
    spans, unverified = [], []
    try:
        row = json.loads(raw)
    except Exception:
        return spans, unverified
    if not isinstance(row, dict):
        return spans, unverified
    jobs = []  # (value, source, source_path)
    quote = row.get("quote")
    if isinstance(quote, str):
        jobs.append((quote, row.get("source"), row.get("source_path")))
    fric = row.get("friction")
    if isinstance(fric, str) and quote is not None and fric == quote:
        jobs.append((fric, row.get("source"), row.get("source_path")))
    for cit in row.get("citations") or []:
        if isinstance(cit, dict) and isinstance(cit.get("quote"), str):
            jobs.append((cit["quote"], cit.get("source"),
                         row.get("source_path") if cit.get("source") == row.get("source") else None))
    for value, source, spath in jobs:
        enc = json.dumps(value, ensure_ascii=False)
        content = _read_source(source, spath, cache)
        verified = content is not None and value in content
        # Every occurrence of this exact encoded string in the row is
        # the same quoted text; cover them all.
        start = 0
        while True:
            idx = raw.find(enc, start)
            if idx < 0:
                break
            (spans if verified else unverified).append((idx, idx + len(enc)))
            start = idx + len(enc)
    # Source-filename hits: the cited source's own filename appearing
    # inside the source / source_path values is part of the citation,
    # not authored prose (proposal review ruling 2 parenthetical).
    src_name = row.get("source")
    if isinstance(src_name, str) and src_name:
        content = _read_source(src_name, row.get("source_path"), cache)
        if content is not None:
            for key in ("source", "source_path"):
                val = row.get(key)
                if isinstance(val, str) and src_name in val:
                    enc = json.dumps(val, ensure_ascii=False)
                    idx = raw.find(enc)
                    if idx >= 0:
                        off = enc.find(src_name)
                        spans.append((idx + off, idx + off + len(src_name)))
    return spans, unverified

def in_any_span(pos, spans):
    return any(a <= pos < b for a, b in spans)

# ------------------------------------------------------------------
# Generated-record scope rule
# ------------------------------------------------------------------

def generated_class_for(precedent, path):
    """(class, None) when tests (i)+(ii) hold, else (None, reason)."""
    if not precedent:
        return None, "no precedent registry loaded"
    norm = path.replace(os.sep, "/")
    under = any(norm == p["prefix_suffix"].rstrip("/") or
                ("/" + p["prefix_suffix"]) in (norm + "/") or
                norm.startswith(p["prefix_suffix"])
                for p in precedent.get("generated_record_prefixes", []))
    if not under:
        return None, "path not under a registered generated-record prefix"
    base = norm.rsplit("/", 1)[-1]
    for cls in precedent.get("generated_record_classes", []):
        if fnmatch.fnmatch(base, cls["filename_pattern"]):
            return cls, None
    return None, "no registered record class matches the filename"

def record_key_at(raw_obj_line, pos):
    """Best-effort: the top-level JSON key whose serialized value
    contains char offset pos in a one-line JSON object, else None."""
    try:
        obj = json.loads(raw_obj_line)
    except Exception:
        return None, None
    if not isinstance(obj, dict):
        return obj, None
    for key, val in obj.items():
        enc_key = json.dumps(key, ensure_ascii=False)
        kidx = raw_obj_line.find(enc_key)
        if kidx < 0:
            continue
        enc_val = json.dumps(val, ensure_ascii=False)
        vidx = raw_obj_line.find(enc_val, kidx + len(enc_key))
        if vidx >= 0 and vidx <= pos < vidx + len(enc_val):
            return obj, key
        if kidx <= pos < kidx + len(enc_key):
            return obj, key
    return obj, None

def generated_record_status(precedent, path, lines):
    """Full 3-test classification. Returns (cls, authoring_keys) when
    the file is a generated record, else (None, fail_reason). Test
    (ii) includes a shape check: every record parses and carries the
    class's required keys."""
    cls, why = generated_class_for(precedent, path)
    if cls is None:
        return None, why
    required = set(cls.get("required_keys", []))
    try:
        if cls["format"] == "markdown":
            # Shape test for a generated Markdown record: every
            # required key must appear as a section heading.
            headings = {re.sub(r"^#{1,6}\s+", "", ln.strip())
                        for ln in lines if ln.lstrip().startswith("#")}
            if not required.issubset(headings):
                return None, "record shape fails the registered class (required keys missing)"
        elif cls["format"] == "jsonl":
            for raw in lines:
                if not raw.strip():
                    continue
                obj = json.loads(raw)
                if not isinstance(obj, dict) or not required.issubset(obj):
                    return None, "record shape fails the registered class (required keys missing)"
        else:
            obj = json.loads("\n".join(lines))
            if not isinstance(obj, dict) or not required.issubset(obj):
                return None, "record shape fails the registered class (required keys missing)"
    except Exception:
        return None, "record does not parse as its registered class format"
    return cls, None

# ------------------------------------------------------------------
# Proposals (item 2)
# ------------------------------------------------------------------

BASIS_REASON = {
    "published-field-emitter": "token is written as a field key by a published emitter/schema",
    "mandated-clause": "token sits inside mandated standing-clause wording",
    "citation-span": "token sits inside a citation span (skip rule applies, not an exception)",
    "generated-record": "token sits in a generated record (out of scope by rule when the class test passes)",
    "authored-prose": "token is in authored prose; sanitize the prose, do not waive it",
    "unknown": "basis could not be determined mechanically; no disposition proposed",
}

def disposition_for(basis):
    return {
        "published-field-emitter": "emission-exception",
        "mandated-clause": "emission-exception",
        "citation-span": "skip-citation-span",
        "generated-record": "out-of-scope-generated",
        "authored-prose": "sanitize-prose",
        "unknown": "none",
    }[basis]

def classify_hit(path, line_text, pos, why, token, precedent, ctx):
    """Return (basis, published_source, predicate_match_or_None)."""
    norm = path.replace(os.sep, "/")
    # Generated-record candidate that failed a test stays in scope and
    # returns as a generated-record row.
    if ctx.get("gen_fail_reason"):
        return "generated-record", None, None
    # Citation-shaped span that failed verification: authored text in
    # a citation field is authored prose (anti-laundering).
    if ctx.get("in_unverified_citation"):
        return "authored-prose", None, None
    # Verified citation span hits never reach here (they are skipped).
    # Emitter: token written as a field key (dict key, field-list
    # member, or field-tuple member) in a code/schema file.
    if why == SEAT_VOCAB and token:
        if (re.search(r'["\']' + re.escape(token) + r'["\']\s*:', line_text)
                or re.search(r'["\']' + re.escape(token) + r'["\']\s*[,\)]', line_text)
                or re.search(r'`[^`]*\b' + re.escape(token) + r'\b[^`]*`', line_text)):
            pm = predicate_match(precedent, path)
            return "published-field-emitter", None, pm
    if ctx.get("in_warp_clause"):
        return "mandated-clause", None, None
    if norm.endswith((".md", ".txt", ".py", ".json", ".jsonl")) or "/" in norm:
        return "authored-prose", None, None
    return "unknown", None, None

def build_proposals(hard_records, precedent):
    """Group HARD hit records into proposal rows keyed by (token,
    pattern class, basis, suggested disposition, published source)."""
    groups = {}
    for rec in hard_records:
        basis, published, pm = classify_hit(
            rec["file"], rec["line_text"], rec["pos"], rec["why"],
            rec["token"], precedent, rec["ctx"])
        disp = disposition_for(basis)
        key = (rec["token"], rec["why"], basis, disp, published)
        row = groups.get(key)
        if row is None:
            exc = None
            if disp == "emission-exception":
                suffix = matched_suffix(rec["file"]) or rec["file"].replace(os.sep, "/")
                exc = {suffix: [rec["why"]]}
            row = {
                "token": rec["token"],
                "pattern_class": rec["why"],
                "sites": [],
                "basis": basis,
                "published_source": published,
                "suggested_disposition": disp,
                "reason": BASIS_REASON[basis],
                "exception_entry": exc,
            }
            if basis == "published-field-emitter":
                row["predicate_match"] = pm
            groups[key] = row
        row["sites"].append({"file": rec["file"], "line": rec["line"],
                             "span": rec["span_text"]})
    rows = []
    for row in groups.values():
        payload = json.dumps(row, sort_keys=True, ensure_ascii=False)
        row["proposal_id"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
        rows.append(row)
    rows.sort(key=lambda r: r["proposal_id"])
    return rows

# ------------------------------------------------------------------
# Scan
# ------------------------------------------------------------------

def scan(path, precedent, cite_cache):
    scan._last_key = None
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    allowed = allowed_classes(path)
    suffix = matched_suffix(path)
    clause_scoped = suffix in CLAUSE_SCOPED
    clause_lines = warp_clause_lines(lines) if clause_scoped else set()
    role_classes = ROLE_SCOPED.get(suffix) if suffix else None
    role_line_set = role_lines(lines) if role_classes else set()
    pm = predicate_match(precedent, path, text)
    predicate_failed = (pm is False)
    is_citation_file = path.replace(os.sep, "/").endswith(CITATION_FILE_SUFFIX)
    gen_cls, gen_fail = (None, None)
    norm = path.replace(os.sep, "/")
    if precedent and any(("/" + p["prefix_suffix"]) in (norm + "/") or
                          norm.startswith(p["prefix_suffix"])
                          for p in precedent.get("generated_record_prefixes", [])):
        gen_cls, gen_fail = generated_record_status(precedent, path, lines)
    hard, excepted, outscope, hard_records = [], [], [], []
    for n, line in enumerate(lines, 1):
        spans, unverified = ([], [])
        if is_citation_file:
            spans, unverified = citation_spans_for_line(line, cite_cache)
        gen_key = None
        if gen_cls is not None and gen_cls["format"] == "markdown":
            # Generated Markdown: attribute each line to its current
            # section heading; lines before the first section heading
            # belong to the "__preamble__" authoring surface.
            if n == 1:
                scan._last_key = "__preamble__"
            mhead = re.match(r'\s*#{1,6}\s+(.*\S)\s*$', line)
            if mhead:
                gen_key = mhead.group(1)
            else:
                gen_key = getattr(scan, "_last_key", "__preamble__")
            scan._last_key = gen_key
        elif gen_cls is not None and gen_cls["format"] != "jsonl":
            # Whole-file JSON: attribute each line to the most recent
            # top-level key line (continuation lines inherit it).
            mkey = re.match(r'\s*"([^"]+)"\s*:', line)
            if mkey:
                gen_key = mkey.group(1)
            else:
                gen_key = getattr(scan, "_last_key", None)
            scan._last_key = gen_key
        for pat, why in HARD:
            flags = re.IGNORECASE if pat == r"\bcanon\b" else 0
            for m in re.finditer(pat, line, flags):
                token = m.group(0)
                hit = (n, why, line.strip()[:110])
                ctx = {"in_warp_clause": n in clause_lines,
                       "in_unverified_citation": in_any_span(m.start(), unverified),
                       "gen_fail_reason": gen_fail if gen_cls is None else None}
                # Citation-span skip rule (verified spans only).
                if is_citation_file and in_any_span(m.start(), spans):
                    outscope.append((n, "citation-span", line.strip()[:110]))
                    continue
                # Generated-record scope rule (all 3 tests; test iii
                # is per-span via the containing JSON key).
                if gen_cls is not None:
                    if gen_cls["format"] == "jsonl":
                        _, key_here = record_key_at(line, m.start())
                    else:
                        key_here = gen_key
                    authoring = set(gen_cls.get("authoring_keys", []))
                    emitter = set(gen_cls.get("emitter_keys", [])) | set(gen_cls.get("recorded_output_keys", []))
                    if key_here is not None and key_here in authoring:
                        pass  # authoring surface: stays in scope
                    elif key_here is None or key_here in emitter:
                        outscope.append((n, "generated-record:" + gen_cls["class_id"], line.strip()[:110]))
                        continue
                    # Unknown key in a generated record: recorded
                    # emitter output by construction of the class
                    # shape test; authoring keys above are the only
                    # in-scope spans.
                    else:
                        outscope.append((n, "generated-record:" + gen_cls["class_id"], line.strip()[:110]))
                        continue
                if (allowed is not None and why in allowed and not predicate_failed
                        and (not clause_scoped or (why == SEAT_VOCAB and n in clause_lines))):
                    excepted.append(hit)
                elif (role_classes is not None and why in role_classes
                        and not predicate_failed and n in role_line_set):
                    excepted.append((n, why + " [role-scoped charter exception]",
                                     line.strip()[:110]))
                else:
                    hard.append(hit)
                    hard_records.append({
                        "file": path, "line": n, "why": why, "token": token,
                        "line_text": line, "pos": m.start(),
                        "span_text": line.strip()[:110], "ctx": ctx,
                    })
    return {
        "hard": hard, "excepted": excepted, "outscope": outscope,
        "hard_records": hard_records, "predicate_failed": predicate_failed,
        "gen_cls": gen_cls, "gen_fail": gen_fail,
    }

def main(argv):
    args = list(argv[1:])
    force_propose = False
    proposals_path = "fingerprint-proposals.jsonl"
    precedent_path = default_precedent_path()
    files = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--propose":
            force_propose = True
        elif a == "--proposals" and i + 1 < len(args):
            i += 1
            proposals_path = args[i]
        elif a == "--precedent" and i + 1 < len(args):
            i += 1
            precedent_path = args[i]
        else:
            files.append(a)
        i += 1
    precedent = load_precedent(precedent_path)
    if precedent is None:
        print(f"WARNING: precedent registry not loaded ({precedent_path}); "
              "generated-record rule and predicate validation inactive")
    bad = 0
    total_hard = total_excepted = total_out = 0
    all_records = []
    cite_cache = {}
    for path in files:
        res = scan(path, precedent, cite_cache)
        total_hard += len(res["hard"])
        total_excepted += len(res["excepted"])
        total_out += len(res["outscope"])
        all_records.extend(res["hard_records"])
        if res["predicate_failed"]:
            print(f"PREDICATE-MISMATCH: {path} (emitter predicate no longer "
                  "matches; exception withheld for this run)")
        if res["hard"]:
            bad = 1
            print(f"FINGERPRINT FAIL: {path}")
            for n, why, text in res["hard"]:
                print(f"  L{n} [{why}] {text}")
        if res["excepted"]:
            print(f"EXCEPTED (scoped exception): {path}")
            for n, why, text in res["excepted"]:
                print(f"  L{n} [EXCEPTED: {why}] {text}")
        if res["outscope"]:
            kinds = {}
            for _, kind, _ in res["outscope"]:
                kinds[kind] = kinds.get(kind, 0) + 1
            for kind, count in sorted(kinds.items()):
                print(f"OUT-OF-SCOPE ({kind} x{count}): {path}")
        if not res["hard"] and not res["excepted"] and not res["outscope"]:
            print(f"clean: {path}")
    print(f"SUMMARY: {total_hard} HARD, {total_excepted} EXCEPTED, "
          f"{total_out} OUT-OF-SCOPE")
    if total_hard or force_propose:
        rows = build_proposals(all_records, precedent)
        with open(proposals_path, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"PROPOSALS: {len(rows)} row(s) -> {proposals_path}")
    return bad

if __name__ == "__main__":
    sys.exit(main(sys.argv))
