#!/usr/bin/env python3
"""pbi-keep-245 entry script (stdlib only).

Performs deterministic reconciliation between pre- and post-aggregate
JSON files. Exits zero only when all aggregates match exactly.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    if len(sys.argv) > 2:
        pre_path = Path(sys.argv[1])
        post_path = Path(sys.argv[2])
    else:
        pre_path = Path("pre_aggregates.json")
        post_path = Path("post_aggregates.json")

    if not pre_path.exists():
        print(f"ERROR: Pre-aggregate file not found: {pre_path}", file=sys.stderr)
        sys.exit(2)
    if not post_path.exists():
        print(f"ERROR: Post-aggregate file not found: {post_path}", file=sys.stderr)
        sys.exit(2)

    with open(pre_path, encoding="utf-8") as f:
        pre = json.load(f)
    with open(post_path, encoding="utf-8") as f:
        post = json.load(f)

    report = {
        "tool": "pbi-keep-245",
        "reconciled": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pre_count": len(pre),
        "post_count": len(post),
        "mismatches": [],
        "missing_in_post": [],
        "extra_in_post": []
    }

    # Compare all keys present in pre
    for k, pre_val in pre.items():
        if k not in post:
            report["reconciled"] = False
            report["missing_in_post"].append(k)
        elif post[k] != pre_val:
            report["reconciled"] = False
            report["mismatches"].append({
                "key": k,
                "pre": pre_val,
                "post": post[k]
            })

    # Check for keys only in post
    for k in post:
        if k not in pre:
            report["reconciled"] = False
            report["extra_in_post"].append(k)

    with open("reconciliation_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    status = "PASS" if report["reconciled"] else "FAIL"
    with open("status.txt", "w", encoding="utf-8") as f:
        f.write(status)

    print(f"pbi-keep-245: {status}")
    if not report["reconciled"]:
        print("Collateral damage detected. See reconciliation_report.json", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
