#!/usr/bin/env python3
import sys
import hashlib
import json
import argparse
from pathlib import Path
from typing import Optional


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def parse_header(package_path: Path) -> dict:
    header = {}
    with open(package_path, "r", encoding="utf-8", errors="replace") as f:
        for raw_line in f:
            line = raw_line.rstrip("\n")
            if not line.startswith("#"):
                break
            content = line[1:].strip()
            if not content or content.startswith("=") or content.startswith("-"):
                continue
            if ":" not in content:
                continue
            key_part, value_part = content.split(":", 1)
            key = key_part.strip().upper().replace(" ", "-").replace("_", "-")
            value = value_part.strip()
            header[key] = value
    return header


def extract_body_bytes(package_path: Path, start_marker: str, end_marker: str) -> Optional[bytes]:
    """Return exact bytes strictly between the two marker lines (markers matched after stripping all trailing whitespace)."""
    start_b = start_marker.encode("utf-8")
    end_b = end_marker.encode("utf-8")
    with open(package_path, "rb") as f:
        lines = f.read().splitlines(keepends=True)

    start_found = False
    body_parts = []
    for line in lines:
        line_stripped = line.rstrip()
        if not start_found:
            if line_stripped == start_b.rstrip():
                start_found = True
            continue
        if line_stripped == end_b.rstrip():
            break
        body_parts.append(line)
    if not start_found or not body_parts:
        return None
    return b"".join(body_parts)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path, help="Path to package script file")
    parser.add_argument("--sidecar", type=Path, default=None, help="Optional classification sidecar JSON")
    args = parser.parse_args()

    if not args.package.exists():
        print("VERDICT: MALFORMED")
        print("ERROR: Package file does not exist")
        return 4

    header = parse_header(args.package)

    if "HASH-SCOPE" not in header:
        print("VERDICT: UNDECLARED-SCOPE")
        print("ERROR: No HASH-SCOPE declared in header")
        return 3

    required = {"FROM", "TO", "SUBJECT", "PREREQUISITES", "BOUNDARIES", "ADMISSION", "PROVENANCE"}
    missing = required - set(header.keys())
    if missing:
        print("VERDICT: MALFORMED")
        print(f"ERROR: Missing envelope fields: {sorted(missing)}")
        return 4

    scope_decl = header["HASH-SCOPE"].strip().upper()
    declared_scope: str = "UNKNOWN"
    stated_hash: Optional[str] = None
    computed_hash: Optional[str] = None
    full_bytes = None

    if scope_decl == "WHOLE-FILE":
        declared_scope = "WHOLE-FILE"
        if "STATED-HASH" in header:
            print("VERDICT: MALFORMED")
            print("ERROR: HASH-SCOPE: WHOLE-FILE together with an embedded STATED-HASH is MALFORMED (sidecar required instead)")
            return 4
        if not args.sidecar or not args.sidecar.exists():
            print("VERDICT: MALFORMED")
            print("ERROR: HASH-SCOPE: WHOLE-FILE requires --sidecar")
            return 4
        key = header.get("SIDECAR-HASH-KEY", "sha256")
        try:
            with open(args.sidecar) as f:
                sidecar = json.load(f)
            stated_hash = sidecar.get(key)
            if not stated_hash:
                print("VERDICT: MALFORMED")
                print(f"ERROR: Key '{key}' not found in sidecar")
                return 4
        except Exception as e:
            print("VERDICT: MALFORMED")
            print(f"ERROR: Cannot read sidecar: {e}")
            return 4
        full_bytes = args.package.read_bytes()
        computed_hash = compute_sha256(full_bytes)

    elif scope_decl == "BODY":
        declared_scope = "BODY"
        start_marker = header.get("BODY-START-MARKER")
        end_marker = header.get("BODY-END-MARKER")
        if not start_marker or not end_marker:
            print("VERDICT: MALFORMED")
            print("ERROR: BODY scope requires BODY-START-MARKER and BODY-END-MARKER")
            return 4
        body_bytes = extract_body_bytes(args.package, start_marker, end_marker)
        if body_bytes is None:
            print("VERDICT: MALFORMED")
            print("ERROR: Could not locate declared body markers")
            return 4
        computed_hash = compute_sha256(body_bytes)
        stated_hash = header.get("STATED-HASH")
        if not stated_hash:
            print("VERDICT: MALFORMED")
            print("ERROR: BODY scope requires STATED-HASH in header")
            return 4

    elif scope_decl.startswith("SIDECAR"):
        declared_scope = "SIDECAR"
        if not args.sidecar or not args.sidecar.exists():
            print("VERDICT: MALFORMED")
            print("ERROR: SIDECAR scope requires --sidecar that exists")
            return 4
        key = header.get("SIDECAR-HASH-KEY", "sha256")
        try:
            with open(args.sidecar) as f:
                sidecar = json.load(f)
            stated_hash = sidecar.get(key)
            if not stated_hash:
                print("VERDICT: MALFORMED")
                print(f"ERROR: Key '{key}' not found in sidecar")
                return 4
        except Exception as e:
            print("VERDICT: MALFORMED")
            print(f"ERROR: Cannot read sidecar: {e}")
            return 4
        full_bytes = args.package.read_bytes()
        computed_hash = compute_sha256(full_bytes)

    else:
        print("VERDICT: UNDECLARED-SCOPE")
        print(f"ERROR: HASH-SCOPE '{header['HASH-SCOPE']}' is not one of WHOLE-FILE, BODY, SIDECAR")
        return 3

    if computed_hash is None or stated_hash is None:
        print("VERDICT: MALFORMED")
        print("ERROR: Could not determine stated or computed hash")
        return 4

    stated_hash = stated_hash.lower()

    if computed_hash == stated_hash:
        print("VERDICT: VERIFIED")
        print(f"SCOPE: {declared_scope}")
        print(f"HASH: {computed_hash}")
        return 0

    # MISMATCH + diagnostic (computes all three scopes)
    print("VERDICT: MISMATCH")
    print(f"SCOPE: {declared_scope}")
    print(f"STATED-HASH: {stated_hash}")
    print(f"COMPUTED-HASH: {computed_hash}")

    matches = []
    # Whole-file
    if declared_scope != "WHOLE-FILE":
        if full_bytes is None:
            full_bytes = args.package.read_bytes()
        full_hash = compute_sha256(full_bytes)
        if full_hash == stated_hash:
            matches.append("WHOLE-FILE")
    # Body
    if declared_scope != "BODY":
        start_m = header.get("BODY-START-MARKER")
        end_m = header.get("BODY-END-MARKER")
        if start_m and end_m:
            body_b = extract_body_bytes(args.package, start_m, end_m)
            if body_b is not None and compute_sha256(body_b) == stated_hash:
                matches.append("BODY")
    # Sidecar
    if args.sidecar and declared_scope != "SIDECAR":
        try:
            with open(args.sidecar) as f:
                sc = json.load(f)
            for k, v in sc.items():
                if isinstance(v, str) and v.lower() == stated_hash:
                    matches.append(f"SIDECAR(key={k})")
                    break
        except Exception as e:
            print(f"DIAGNOSTIC: Cannot read sidecar for mismatch analysis: {e}")

    if matches:
        print(f"DIAGNOSTIC: Stated hash matches scope(s): {', '.join(matches)}")
        if declared_scope == "WHOLE-FILE" and "BODY" in matches:
            print("PROBABLE-CAUSE: Hash scope confusion (package stated BODY hash, receiver computed WHOLE-FILE)")
        elif declared_scope == "BODY" and "WHOLE-FILE" in matches:
            print("PROBABLE-CAUSE: Hash scope confusion (package stated BODY hash, receiver computed WHOLE-FILE)")
    else:
        print("DIAGNOSTIC: Stated hash matches no other computable scope")

    return 2


if __name__ == "__main__":
    sys.exit(main())
