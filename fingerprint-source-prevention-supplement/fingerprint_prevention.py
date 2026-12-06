#!/usr/bin/env python3
"""fingerprint-source-prevention-supplement entry script.

Authoring-time gate that prevents injection of fingerprinting prose at source.
Implements Track C prevention per Robb ruling 2026-12-04. Runs on all new
authored artifacts (code, docs, comments, logs, handoff strings).

Forbidden classes (2026-11-27 rule):
- Phoenix bylines / authorship attribution
- "seat" vocabulary (seat names, author-seat, builder seat)
- Vendor names used as authors
- Production history / draft strings ("DRAFT - Phoenix working copy only...")
- Any handoff boilerplate containing the above

Exceptions are explicitly allowlisted per-file + per-pattern and reported
as EXCEPTED (never silently passed). Matches scanner's own pattern files,
weights, and registry internals.

Outputs scan_report.json and exits non-zero on violation.
"""

import sys
import json
import re
from pathlib import Path
from typing import List, Dict

FORBIDDEN_PATTERNS = [
    re.compile(r'Phoenix', re.IGNORECASE),
    re.compile(r'\bseat\b', re.IGNORECASE),
    re.compile(r'\bbuilder.?seat\b', re.IGNORECASE),
    re.compile(r'DRAFT - Phoenix working copy only', re.IGNORECASE),
    re.compile(r'byline', re.IGNORECASE),
    re.compile(r'production history', re.IGNORECASE),
    re.compile(r'authorship attribution', re.IGNORECASE),
]

# Per-file + per-pattern-class allowlist. Must be reported as EXCEPTED.
EXCEPTIONS: Dict[str, List[str]] = {
    "fingerprint_scan.py": ["Phoenix", "seat"],
    "fingerprint_sweeper.py": ["Phoenix", "seat"],
    "pattern_definitions.py": ["Phoenix", "seat"],
    "weights.json": ["Phoenix"],
    "registry.py": ["seat"],
    # Any new scanner-internal files must be added here with justification
}

def is_excepted(rel_path: str, pattern: re.Pattern) -> bool:
    pat_name = pattern.pattern.lower()
    for excepted_pattern in EXCEPTIONS.get(rel_path, []):
        if excepted_pattern.lower() in pat_name or excepted_pattern.lower() in pat_name:
            return True
    return False


def scan_file(file_path: Path) -> List[str]:
    try:
        rel_path = str(file_path.relative_to(Path.cwd()))
    except ValueError:
        # Artifact dir outside the cwd (the normal battery/invocation
        # shape): fall back to the file name so per-file exception
        # matching still works instead of crashing the scan.
        rel_path = file_path.name
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception:
        return [f"READ_ERROR: {rel_path}"]

    issues = []
    for pattern in FORBIDDEN_PATTERNS:
        if pattern.search(content):
            if is_excepted(rel_path, pattern):
                issues.append(f"EXCEPTED: {pattern.pattern} in {rel_path} (tool-internal)")
            else:
                issues.append(f"FORBIDDEN: {pattern.pattern} found in {rel_path}")
    return issues


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 fingerprint_prevention.py <artifact_dir>")
        sys.exit(2)

    artifact_dir = Path(sys.argv[1])
    if not artifact_dir.exists():
        print(f"ERROR: Directory {artifact_dir} does not exist")
        sys.exit(2)

    all_issues: List[str] = []

    # Scan all relevant files
    for ext in ("*.py", "*.md", "*.txt", "*.json", "*.log", "*.yml", "*.yaml"):
        for f in artifact_dir.rglob(ext):
            all_issues.extend(scan_file(f))

    has_forbidden = any("FORBIDDEN" in issue for issue in all_issues)

    report = {
        "tool": "fingerprint-source-prevention-supplement",
        "status": "PASS" if not has_forbidden else "FAIL",
        "timestamp": "2026-12-05",
        "issues": all_issues,
        "summary": ("All future authoring is now clean at source. "
                   "Exceptions reported EXPLICITLY where allowed.")
    }

    with open("scan_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    for issue in all_issues:
        print(issue)

    if has_forbidden:
        print("\nTrack C prevention failed: fingerprint prose injected at source.")
        sys.exit(1)

    print("\nTrack C prevention passed. Artifact is clean at source.")
    sys.exit(0)


if __name__ == "__main__":
    main()
