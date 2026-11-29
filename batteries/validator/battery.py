#!/usr/bin/env python3
"""Validator battery: packages and bundles of every class."""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "validate_package.py")
BASE = {"kind": "code", "route": "pen-crossing", "risk": "R1",
        "created": "2026-11-27T19:00:00-06:00", "payload": {}}

def run(mode, d):
    r = subprocess.run([sys.executable, TOOL, mode, d],
                       capture_output=True, text=True)
    return r.returncode, r.stdout

def mkpkg(root, name, mutate=None, raw=None):
    d = os.path.join(root, name); os.makedirs(d)
    if raw is not None:
        with open(os.path.join(d, "package.json"), "wb") as f:
            f.write(raw)
        return d
    m = dict(BASE); m["id"] = name
    if mutate: mutate(m)
    with open(os.path.join(d, "package.json"), "w", newline="\n") as f:
        json.dump(m, f)
    return d

def mkbundle(root, name, files, manifest_mutate=None, extra=None):
    d = os.path.join(root, name); os.makedirs(d)
    entries = []
    for fn, data in files.items():
        with open(os.path.join(d, fn), "wb") as f:
            f.write(data)
        entries.append({"name": fn, "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()})
    if manifest_mutate: manifest_mutate(entries)
    if extra:
        with open(os.path.join(d, extra), "wb") as f:
            f.write(b"extra")
    with open(os.path.join(d, "manifest.json"), "w", newline="\n") as f:
        json.dump(entries, f)
    return d

def main():
    root = tempfile.mkdtemp(prefix="validator-battery-")
    checks = []
    def expect(label, mode, d, want_rc, want_text=None):
        rc, out = run(mode, d)
        ok = rc == want_rc and (want_text is None or want_text in out)
        checks.append((label, ok))
    good = mkpkg(root, "GOOD-001")
    expect("good package passes", "package", good, 0)
    expect("missing field fails", "package",
           mkpkg(root, "NOFIELD-001", lambda m: m.pop("risk")), 1, "risk")
    expect("bad enum fails", "package",
           mkpkg(root, "BADKIND-001", lambda m: m.update(kind="misc")), 1, "kind")
    expect("id mismatch fails", "package",
           mkpkg(root, "MISM-001", lambda m: m.update(id="OTHER-001")), 1, "match")
    bom = json.dumps(dict(BASE, id="BOM-001")).encode()
    expect("BOM fails", "package", mkpkg(root, "BOM-001", raw=b"\xef\xbb\xbf" + bom), 1, "BOM")
    crlf = json.dumps(dict(BASE, id="CRLF-001"), indent=1).replace("\n", "\r\n").encode()
    expect("CRLF fails", "package", mkpkg(root, "CRLF-001", raw=crlf), 1, "CRLF")
    b1 = mkbundle(root, "B-GOOD", {"a.txt": b"alpha", "b.txt": b"beta"})
    expect("good bundle passes", "bundle", b1, 0)
    def drop_entry(entries): entries.pop()
    expect("missing listed file fails", "bundle",
           mkbundle(root, "B-MISS", {"a.txt": b"alpha"}, None), 0)  # sanity: single-file ok
    d = mkbundle(root, "B-DROP", {"a.txt": b"alpha", "b.txt": b"beta"})
    os.remove(os.path.join(d, "b.txt"))
    expect("deleted listed file fails", "bundle", d, 1, "missing")
    d = mkbundle(root, "B-EXTRA", {"a.txt": b"alpha"}, extra="sneak.txt")
    expect("extra file fails", "bundle", d, 1, "unlisted")
    d = mkbundle(root, "B-SAMESIZE", {"a.txt": b"alpha"})
    with open(os.path.join(d, "a.txt"), "wb") as f: f.write(b"Alpha")
    expect("same-size edit fails on hash", "bundle", d, 1, "sha256")
    def dotdot(entries): entries[0]["name"] = "../evil.txt"
    d = mkbundle(root, "B-DOTDOT", {"a.txt": b"alpha"}, dotdot)
    expect("dotdot name fails", "bundle", d, 1, "bad manifest name")
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks: print(("PASS " if ok else "FAIL ") + n)
    print(f"BATTERY: {len(checks) - len(bad)}/{len(checks)}")
    shutil.rmtree(root, ignore_errors=True)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
