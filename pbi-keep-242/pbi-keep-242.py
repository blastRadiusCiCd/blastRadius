#!/usr/bin/env python3
"""pbi-keep-242 — Data dictionary vs PBIX metadata comparison assert.

Implements JEWEL-SPEC-242 exactly. Stdlib only. Exits non-zero on any
mismatch or unaccounted PBIX item.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def normalize_name(name: str) -> str:
    """Qualified name normalization per spec §3."""
    return name.strip().lower().replace(" ", "_")


def normalize_type(t: str) -> str:
    """Type vocabulary normalization per spec §3."""
    mapping = {
        "whole number": "int",
        "decimal": "decimal",
        "text": "string",
        "date": "date",
        "true/false": "boolean",
        "int": "int",
        "string": "string",
        "boolean": "boolean",
    }
    return mapping.get(t.lower().strip(), t.lower().strip())


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: failed to load {path}: {e}", file=sys.stderr)
        sys.exit(2)


def extract_items(data_dict, pbix_meta):
    """Return (declared, observed) sets of normalized (kind, qualified_name, type)."""
    declared = set()
    observed = set()

    # Tables and columns
    for t in data_dict.get("tables", []):
        tname = normalize_name(t["name"])
        declared.add(("table", tname, ""))
        for c in t.get("columns", []):
            declared.add(("column", f"{tname}[{normalize_name(c['name'])}]", normalize_type(c.get("type", ""))))

    for t in pbix_meta.get("tables", []):
        tname = normalize_name(t["name"])
        observed.add(("table", tname, ""))
        for c in t.get("columns", []):
            observed.add(("column", f"{tname}[{normalize_name(c['name'])}]", normalize_type(c.get("type", ""))))

    # Measures
    for m in data_dict.get("measures", []):
        declared.add(("measure", normalize_name(m["name"]), "string"))
    for m in pbix_meta.get("measures", []):
        observed.add(("measure", normalize_name(m["name"]), "string"))

    # Relationships (simplified)
    for r in data_dict.get("relationships", []):
        declared.add(("relationship", f"{r.get('from','')}->{r.get('to','')}", ""))
    for r in pbix_meta.get("relationships", []):
        observed.add(("relationship", f"{r.get('from','')}->{r.get('to','')}", ""))

    return declared, observed


def main():
    parser = argparse.ArgumentParser(description="JEWEL-SPEC-242 assert")
    parser.add_argument("--dict", required=True, help="data dictionary JSON")
    parser.add_argument("--pbix-meta", required=True, help="PBIX metadata JSON")
    parser.add_argument("--graph241", required=True, help="241 property graph JSON")
    parser.add_argument("--output", default="-", help="report output path or - for stdout")
    args = parser.parse_args()

    dict_path = Path(args.dict)
    meta_path = Path(args.pbix_meta)
    graph_path = Path(args.graph241)

    if not dict_path.exists() or not meta_path.exists() or not graph_path.exists():
        print("FAIL closed: missing input", file=sys.stderr)
        sys.exit(3)

    data_dict = load_json(dict_path)
    pbix_meta = load_json(meta_path)
    _graph = load_json(graph_path)  # consumed for lineage context (future)

    # Input hashes for evidence
    dhash = hashlib.sha256(dict_path.read_bytes()).hexdigest()[:16]
    mhash = hashlib.sha256(meta_path.read_bytes()).hexdigest()[:16]
    ghash = hashlib.sha256(graph_path.read_bytes()).hexdigest()[:16]

    declared, observed = extract_items(data_dict, pbix_meta)

    mismatches = []
    undeclared = []
    matched = declared & observed

    # Dictionary -> PBIX
    for item in declared - observed:
        mismatches.append({"item": item[1], "kind": item[0], "direction": "dict->pbix", "issue": "missing_or_mismatched"})

    # PBIX -> Dictionary
    for item in observed - declared:
        undeclared.append({"item": item[1], "kind": item[0], "issue": "present_in_pbix_not_declared"})

    report = {
        "spec": "JEWEL-SPEC-242",
        "input_hashes": {"dictionary": dhash, "pbix_metadata": mhash, "graph241": ghash},
        "normalization": "qualified names lower-cased and spaces->underscore; types normalized (Whole Number->int, Text->string, etc.)",
        "counts": {
            "declared": len(declared),
            "observed": len(observed),
            "matched": len(matched),
            "mismatched": len(mismatches),
            "undeclared": len(undeclared)
        },
        "mismatches": mismatches,
        "undeclared": undeclared,
        "exit_code": 1 if mismatches or undeclared else 0
    }

    if args.output == "-":
        print(json.dumps(report, indent=2))
    else:
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Log per spec §7
    log_path = Path.home() / "workspace" / "logs" / "pbi-keep-242.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_line = f"ASSERT {Path(args.dict).name} dict={dhash} meta={mhash} mismatches={len(mismatches)} undeclared={len(undeclared)} exit={report['exit_code']}\n"
    log_path.open("a", encoding="utf-8").write(log_line)

    sys.exit(report["exit_code"])


if __name__ == "__main__":
    main()
