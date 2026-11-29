#!/usr/bin/env python3
"""Factory-sync packager: packs the current factory set -
as registered in REGISTRY.json - into one sync bundle with
a W4 manifest and pins, so the on-prem factory can be
brought current through the pen. Verify mode extracts the
bundle to a scratch tree and runs every battery it finds:
the set must arrive working, not just arrive.

Destination whitelist (REGISTRY.json "destinations", Robb
directive 2026-11-27 after ARCH-000084 welded the home-node
laptop kit into a work-bound bundle): packing takes a
destination (default "work"); every registered item carries
an explicit destinations whitelist, and any item not
whitelisted for the bundle's destination is EXCLUDED -
loudly, on stdout and in the bundle's destination.json -
never silently included. An entry with no destinations
list fails the pack loud: fail-closed, no default.

Bundle-copy sanitize transform: the source GAP-LOG.md is a
historical log and keeps its history; the copy staged into a
bundle is prose-sanitized at pack time so the shipped copy
carries no actor/vendor fingerprint (names and old role
vocabulary become neutral role words). The transform is NOT
implemented here: pack time delegates to the single
implementation of record, packaging/sanitize_gap_log.py
(REGISTRY id "gap_log_sanitize"). The delegation is named in
the bundle's destination.json under "transforms" with its
changed-line count - applied loudly, never silently."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, zipfile

TS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
DESTINATIONS = ("work", "home-node", "phone")
# Factory record files that ride with every destination bundle: the
# registry IS the whitelist source (the receiving auditor needs it to
# consult the whitelist first), the gap log is the factory history.
EXTRAS = ("REGISTRY.json", "GAP-LOG.md")

def _load_gaplog_sanitize():
    """Load the single GAP-LOG sanitize implementation of
    record: packaging/sanitize_gap_log.py (REGISTRY id
    gap_log_sanitize). Loaded by path so this packer carries
    no second copy of the rules."""
    path = os.path.join(TS, "packaging", "sanitize_gap_log.py")
    spec = importlib.util.spec_from_file_location("sanitize_gap_log", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def sanitize_gaplog_copy(path):
    """Sanitize a staged bundle copy of GAP-LOG.md by delegating
    to packaging/sanitize_gap_log.py; the source log is never
    rewritten. Returns the number of lines the transform
    changed."""
    text = open(path, encoding="utf-8").read()
    cleaned = _load_gaplog_sanitize().sanitize(text)
    if cleaned == text:
        return 0
    before, after = text.splitlines(), cleaned.splitlines()
    changed = sum(1 for a, b in zip(before, after) if a != b)
    changed += abs(len(before) - len(after))
    open(path, "w", encoding="utf-8").write(cleaned)
    return changed

def load_registry():
    return json.load(open(os.path.join(TS, "REGISTRY.json")))

def whitelist_decisions(reg, destination):
    """Split registered entries into (included, excluded) for a
    destination. Fail loud on an unknown destination, an entry
    with no destinations list, or an unknown destination name in
    a list - a missing whitelist is a defect, never a pass."""
    if destination not in DESTINATIONS:
        raise ValueError(f"unknown destination '{destination}' (vocabulary: {', '.join(DESTINATIONS)})")
    included, excluded = [], []
    for branch in reg["branches"].values():
        for entry in branch:
            dests = entry.get("destinations")
            if not isinstance(dests, list) or not dests:
                raise ValueError(
                    f"registry entry '{entry.get('id', '?')}' has no destinations whitelist - "
                    "fail-closed: seed it explicitly, never default-include")
            bad = [d for d in dests if d not in DESTINATIONS]
            if bad:
                raise ValueError(f"registry entry '{entry['id']}' names unknown destinations {bad}")
            rec = {"id": entry["id"], "tool": entry["tool"], "destinations": list(dests)}
            if destination in dests:
                included.append(rec)
            else:
                rec["reason"] = f"not whitelisted for '{destination}' (whitelisted: {', '.join(dests)})"
                excluded.append(rec)
    return included, excluded

def factory_dirs(destination="work", reg=None):
    """Top-level tool dirs for a destination, plus the decisions.
    A dir ships only if every registered entry rooted in it is
    whitelisted for the destination; a mixed dir is excluded
    whole and its entries are reported as excluded."""
    reg = reg or load_registry()
    included, excluded = whitelist_decisions(reg, destination)
    by_dir = {}
    for rec in included:
        by_dir.setdefault(rec["tool"].split("/")[0], []).append(rec)
    excl_dirs = {rec["tool"].split("/")[0] for rec in excluded}
    dirs = sorted(d for d in by_dir if d not in excl_dirs)
    dropped = [rec for d, recs in by_dir.items() if d in excl_dirs for rec in recs]
    for rec in dropped:
        rec["reason"] = (f"directory '{rec['tool'].split('/')[0]}' excluded whole: "
                          "another entry in it is not whitelisted for this destination")
    return dirs, included, excluded + dropped

def pins_for(tree):
    pins = []
    for root, _, files in os.walk(tree):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, tree).replace(os.sep, "/")
            if rel in ("manifest.json", "pins.json"):
                continue
            data = open(p, "rb").read()
            pins.append({"name": rel, "bytes": len(data),
                         "sha256": hashlib.sha256(data).hexdigest()})
    return sorted(pins, key=lambda x: x["name"])

def pack(out_zip=None, destination="work"):
    out_zip = out_zip or os.path.join(HERE, "factory-sync.zip")
    dirs, included, excluded = factory_dirs(destination)
    for rec in excluded:
        print(f"EXCLUDED for destination '{destination}': {rec['id']} ({rec['tool']}) - {rec['reason']}")
    stage = os.path.join(HERE, "build", "factory")
    shutil.rmtree(os.path.join(HERE, "build"), ignore_errors=True)
    os.makedirs(stage)
    for d in dirs:
        src = os.path.join(TS, d)
        dst = os.path.join(stage, d)
        # "factory-sync.zip" is this packer's own output artifact: never
        # stage a stale prior bundle inside a new one (it would smuggle
        # excluded content past the whitelist, nested).
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "build", "factory-sync.zip"))
    for extra in EXTRAS:
        shutil.copy(os.path.join(TS, extra), os.path.join(stage, extra))
    transforms = []
    gaplog_copy = os.path.join(stage, "GAP-LOG.md")
    if os.path.isfile(gaplog_copy):
        n_lines = sanitize_gaplog_copy(gaplog_copy)
        transforms.append({"file": "GAP-LOG.md",
                           "transform": "packaging/sanitize_gap_log.py (delegated)",
                           "registry_id": "gap_log_sanitize",
                           "scope": "bundle copy only; source log history untouched",
                           "lines_changed": n_lines})
        print(f"TRANSFORM packaging/sanitize_gap_log.py [gap_log_sanitize] applied to bundle copy of GAP-LOG.md: {n_lines} lines changed")
    dest_rec = {"destination": destination,
                "rule": "destination whitelist consulted first: included = whitelisted for this destination; excluded = not whitelisted, kept out of this bundle at pack time",
                "included": included, "excluded": excluded, "extras": list(EXTRAS),
                "transforms": transforms}
    json.dump(dest_rec, open(os.path.join(stage, "destination.json"), "w"), indent=2)
    pins = pins_for(stage)
    json.dump([p["name"] for p in pins], open(os.path.join(stage, "manifest.json"), "w"), indent=2)
    json.dump(pins, open(os.path.join(stage, "pins.json"), "w"), indent=2)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(stage):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, stage).replace(os.sep, "/"))
    return out_zip, len(pins)

def verify_pins(tree):
    pins = {p["name"]: p for p in json.load(open(os.path.join(tree, "pins.json")))}
    manifest = json.load(open(os.path.join(tree, "manifest.json")))
    if sorted(pins) != sorted(manifest):
        return False, "manifest and pins disagree"
    for name, pin in pins.items():
        p = os.path.join(tree, name)
        if not os.path.isfile(p):
            return False, f"missing {name}"
        data = open(p, "rb").read()
        if len(data) != pin["bytes"] or hashlib.sha256(data).hexdigest() != pin["sha256"]:
            return False, f"pin mismatch {name}"
    return True, "pins verified"

def verify_destination(tree):
    p = os.path.join(tree, "destination.json")
    if not os.path.isfile(p):
        return False, "destination.json missing - bundle predates the destination whitelist"
    rec = json.load(open(p))
    if rec.get("destination") not in DESTINATIONS:
        return False, f"destination.json names unknown destination '{rec.get('destination')}'"
    dest = rec["destination"]
    included_tops = {e["tool"].split("/")[0] for e in rec.get("included", [])}
    for rec_e in rec.get("excluded", []):
        top = rec_e["tool"].split("/")[0]
        if top not in included_tops and os.path.exists(os.path.join(tree, top)):
            return False, f"excluded item leaked into bundle: {rec_e['id']} ({top}/ present, destination {dest})"
    return True, f"destination {dest} whitelist decisions recorded"

def verify(zip_path, scratch):
    shutil.rmtree(scratch, ignore_errors=True)
    os.makedirs(scratch)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(scratch)
    ok, msg = verify_pins(scratch)
    if not ok:
        return False, msg
    ok, msg = verify_destination(scratch)
    if not ok:
        return False, msg
    scores = []
    for root, _, files in os.walk(scratch):
        for fn in sorted(files):
            if fn.startswith("battery") and os.path.relpath(os.path.join(root, fn), scratch) != "factory-sync/battery.py":
                r = subprocess.run([sys.executable, os.path.join(root, fn)],
                                   capture_output=True, text=True, cwd=root)
                tail = [ln for ln in r.stdout.splitlines() if ln.startswith("BATTERY")]
                scores.append(f"{os.path.relpath(root, scratch)}/{fn}: {tail[-1] if tail else 'NO SCORE'} rc={r.returncode}")
                if r.returncode != 0:
                    return False, "battery failed in extracted tree: " + scores[-1]
    return True, " | ".join(scores)

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "verify":
        ok, msg = verify(args[1], args[2])
        print(("VERIFY PASS: " if ok else "VERIFY FAIL: ") + msg)
        sys.exit(0 if ok else 1)
    if args and args[0] == "pack":
        args = args[1:]
    destination = args[0] if args else "work"
    out = args[1] if len(args) > 1 else None
    zp, n = pack(out, destination)
    print(f"PACKED {n} files for destination '{destination}' -> {zp}")
