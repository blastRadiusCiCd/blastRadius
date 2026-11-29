import json
import hashlib
from pathlib import Path
from typing import Callable, Dict, Any
from collections import defaultdict


def _is_prose_log(relative_path: str) -> bool:
    """Return True for files classified as prose-log.
    GAP-LOG.md is the only prose-log file named in evidence.
    """
    return Path(relative_path).name == "GAP-LOG.md"


def _compute_line_sha(line: str) -> str:
    """SHA256 of original line with trailing newline removed."""
    return hashlib.sha256(line.rstrip('\n').encode('utf-8')).hexdigest()


def _load_replacement_table() -> Dict[tuple, str]:
    """Human-authored per-line replacement table.
    Key = (relative_file, 1-based_line_number, sha256_of_original_line).
    Table is never generated mechanically. Any HARD hit without an
    exact key fails the build.
    """
    # In deployed tool this dict is loaded from a reviewed JSON file
    # that lives alongside the scanner pattern definitions. All entries
    # use exact SHAs computed from the verified source log.
    return {}


def apply_sanitize_transform(
    staged_bundle_path: str,
    scan: Callable[[str], list]
) -> dict:
    """Sanitize transform for prose-log files in bundle copy only.
    Source tree is never written. Returns JSON-serializable record
    for bundle manifest. Re-scans after transform; any remaining
    HARD hit fails the build.
    """
    bundle_root = Path(staged_bundle_path)
    if not bundle_root.is_dir():
        raise FileNotFoundError(f"Staged bundle tree not found: {staged_bundle_path}")

    replacement_table = _load_replacement_table()

    transform_record = {
        "transform": "sanitize_prose_v1",
        "applied_to": [],
        "files": {},
        "verified_clean": False
    }

    # Initial scan of staged copy
    hits = scan(str(bundle_root))

    hard_prose_hits = [
        h for h in hits
        if h.get("class") == "HARD" and _is_prose_log(h.get("file", ""))
    ]

    # Collect replacements against original file content to support
    # multiple hits per line and ensure SHA is always of original.
    file_data = defaultdict(lambda: {"lines": None, "changes": {}})
    for hit in hard_prose_hits:
        rel_file = hit["file"]
        line_no = int(hit["line"])
        data = file_data[rel_file]
        if data["lines"] is None:
            file_path = bundle_root / rel_file
            with open(file_path, encoding="utf-8") as f:
                data["lines"] = f.readlines()
        lines = data["lines"]
        if line_no < 1 or line_no > len(lines):
            raise ValueError(f"Line {line_no} out of range in {rel_file}")

        original_line = lines[line_no - 1]
        line_sha = _compute_line_sha(original_line)
        key = (rel_file, line_no, line_sha)

        if key not in replacement_table:
            raise RuntimeError(
                f"No human-authored replacement for HARD hit. "
                f"key={key} text={hit.get('text','')!r}"
            )

        data["changes"][line_no] = (line_sha, replacement_table[key])

    # Apply all validated replacements (once per line per file)
    for rel_file, data in file_data.items():
        lines = data["lines"]
        file_entry = {
            "lines_changed": [],
            "original_line_hashes": {},
        }
        for line_no, (line_sha, replacement) in data["changes"].items():
            lines[line_no - 1] = replacement + "\n"
            file_entry["lines_changed"].append(line_no)
            file_entry["original_line_hashes"][str(line_no)] = line_sha

        with open(bundle_root / rel_file, "w", encoding="utf-8") as f:
            f.writelines(lines)

        transform_record["files"][rel_file] = file_entry

    transform_record["applied_to"] = sorted(transform_record["files"].keys())

    # Record final hashes of transformed files
    for rel_file, data in transform_record["files"].items():
        content = (bundle_root / rel_file).read_text(encoding="utf-8")
        data["result_hash"] = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    # Re-scan verification
    post_hits = scan(str(bundle_root))
    remaining_hard = [
        h for h in post_hits
        if h.get("class") == "HARD"
    ]
    if remaining_hard:
        raise RuntimeError(f"Sanitization incomplete. Remaining HARD hits: {remaining_hard}")

    transform_record["verified_clean"] = True
    return transform_record
