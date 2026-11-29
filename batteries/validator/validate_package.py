#!/usr/bin/env python3
"""Standalone verifier for bus packages and return bundles.

Package mode (contract + wire-format rules):
  package.json exists; envelope JSON is UTF-8, no BOM, LF only;
  required fields present; id equals the folder name; kind,
  route, risk within their allowed sets.
Bundle mode (return verification from the manifest alone):
  manifest.json is a JSON array of {name, bytes, sha256};
  names relative, no ".."; every listed file exists with
  matching byte count and SHA-256; no unlisted files.

Usage:
  validate_package.py package <dir>
  validate_package.py bundle <dir>
Exit 0 = pass, 1 = fail (reasons printed, one per line).
"""
import hashlib, json, os, sys

KINDS = {"code", "check", "research", "transport", "smoke"}
ROUTES = {"bus-local", "pen-crossing"}
RISKS = {"R0", "R1", "R2"}
REQUIRED = ["id", "kind", "route", "risk", "created", "payload"]

def encoding_problems(path):
    with open(path, "rb") as f:
        raw = f.read()
    out = []
    if raw.startswith(b"\xef\xbb\xbf"):
        out.append("envelope has a BOM")
    if b"\r\n" in raw:
        out.append("envelope has CRLF line endings")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        out.append("envelope is not UTF-8")
    return out

def check_package(d):
    fails = []
    pj = os.path.join(d, "package.json")
    if not os.path.isfile(pj):
        return ["package.json missing"]
    fails += encoding_problems(pj)
    try:
        with open(pj, encoding="utf-8") as f:
            m = json.load(f)
    except Exception:
        return fails + ["package.json unparseable"]
    for field in REQUIRED:
        if field not in m:
            fails.append(f"required field '{field}' missing")
    if "id" in m and m["id"] != os.path.basename(os.path.abspath(d)):
        fails.append("id does not match folder name")
    if m.get("kind") not in KINDS and "kind" in m:
        fails.append(f"kind '{m['kind']}' not allowed")
    if m.get("route") not in ROUTES and "route" in m:
        fails.append(f"route '{m['route']}' not allowed")
    if m.get("risk") not in RISKS and "risk" in m:
        fails.append(f"risk '{m['risk']}' not allowed")
    return fails

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def check_bundle(d):
    fails = []
    mf = os.path.join(d, "manifest.json")
    if not os.path.isfile(mf):
        return ["manifest.json missing"]
    fails += encoding_problems(mf)
    try:
        with open(mf, encoding="utf-8") as f:
            entries = json.load(f)
    except Exception:
        return fails + ["manifest.json unparseable"]
    if not isinstance(entries, list):
        return fails + ["manifest is not an array"]
    listed = set()
    for e in entries:
        name = e.get("name", "")
        if not name or ".." in name.split("/"):
            fails.append(f"bad manifest name '{name}'")
            continue
        listed.add(name)
        p = os.path.join(d, name)
        if not os.path.isfile(p):
            fails.append(f"listed file missing: {name}")
            continue
        size = os.path.getsize(p)
        if size != e.get("bytes"):
            fails.append(f"byte count mismatch: {name}")
        if sha256_of(p) != e.get("sha256"):
            fails.append(f"sha256 mismatch: {name}")
    for root, _dirs, files in os.walk(d):
        for fn in files:
            rel = os.path.relpath(os.path.join(root, fn), d)
            if rel != "manifest.json" and rel not in listed:
                fails.append(f"unlisted file present: {rel}")
    return fails

def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("package", "bundle"):
        print(__doc__)
        return 2
    mode, d = sys.argv[1], sys.argv[2]
    fails = check_package(d) if mode == "package" else check_bundle(d)
    if fails:
        for f in fails:
            print("FAIL " + f)
        return 1
    print(f"PASS {mode} {os.path.basename(os.path.abspath(d))}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
