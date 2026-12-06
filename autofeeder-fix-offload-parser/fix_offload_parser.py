#!/usr/bin/env python3
"""Hardenend offload markdown parser for GROK FEEDER CONTEXT PACKET.

Guarantees zero unparsed items. Residual segments are routed as judgment
artifacts carrying the full tier trail (S12).
"""

import sys
import re
import json
from pathlib import Path
from typing import Dict, Any


def parse_header(lines: list[str], idx: int) -> tuple[Dict[str, str], int]:
    header: Dict[str, str] = {}
    i = idx
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("# GROK FEEDER CONTEXT PACKET"):
            header["title"] = "GROK FEEDER CONTEXT PACKET"
            i += 1
            continue
        if line.startswith("===") or line.startswith(">>> FILE:") or line.startswith("## MANDATORY CONTEXT"):
            break
        if ": " in line:
            key, val = line.split(": ", 1)
            header[key.strip()] = val.strip()
        i += 1
    return header, i


def extract_section(lines: list[str], start: int, end_marker) -> tuple[str, int]:
    markers = (end_marker,) if isinstance(end_marker, str) else end_marker
    content = []
    i = start
    while i < len(lines):
        if any(lines[i].strip().startswith(m) for m in markers):
            i += 1
            break
        content.append(lines[i])
        i += 1
    return "\n".join(content).strip(), i


def parse_subject_files(lines: list[str], start: int) -> tuple[Dict[str, str], list[str], int]:
    files: Dict[str, str] = {}
    unparsed: list[str] = []
    i = start

    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        m = re.match(r">>> FILE:?\s*(.+)", line)
        if m:
            filepath = m.group(1).strip()
            i += 1
            content_lines = []
            while i < len(lines) and not lines[i].strip().startswith("<<< END FILE"):
                content_lines.append(lines[i])
                i += 1
            files[filepath] = "\n".join(content_lines).rstrip()
            if i < len(lines):
                i += 1
            continue

        if line and not line.startswith("<<< END FILE"):
            unparsed.append(lines[i])
        i += 1

    return files, unparsed, i


def parse_offload(text: str) -> Dict[str, Any]:
    lines = text.splitlines()
    result: Dict[str, Any] = {
        "header": {},
        "mandatory_context": "",
        "task_directive": "",
        "subject_files": {},
        "unparsed": [],
        "judgments": []
    }

    i = 0
    result["header"], i = parse_header(lines, i)

    # Mandatory context
    while i < len(lines) and not lines[i].strip().startswith("## MANDATORY CONTEXT"):
        i += 1
    if i < len(lines):
        i += 1
    result["mandatory_context"], i = extract_section(
        lines, i, ("## TASK DIRECTIVE", "## SUBJECT")
    )

    # Task directive: when the mandatory section was terminated by the
    # TASK DIRECTIVE heading, that heading line is the one just consumed
    # (lines[i-1]); the directive body runs to the SUBJECT heading. When
    # the mandatory section was terminated by SUBJECT instead, there is
    # no directive and subject parsing starts at i (already past the
    # SUBJECT heading).
    if i > 0 and lines[i - 1].strip().startswith("## TASK DIRECTIVE"):
        result["task_directive"], i = extract_section(
            lines, i, "## SUBJECT"
        )

    # Subject files + trailing material
    files, unparsed, _ = parse_subject_files(lines, i)
    result["subject_files"] = files
    result["unparsed"] = unparsed

    if unparsed:
        judgment = (
            "# Judgment — Unparsed Offload Segment\n\n"
            "The following material could not be mapped to a known structural "
            "element of the GROK FEEDER CONTEXT PACKET:\n\n"
            "```markdown\n" + "\n".join(unparsed) + "\n```\n\n"
            f"Full tier trail: {result['header'].get('ID', 'unknown')} "
            "→ autofeeder-fix-offload-parser (S12)"
        )
        result["judgments"].append(judgment)

    return result


def main() -> None:
    text = sys.stdin.read()

    parsed = parse_offload(text)

    Path("structured.json").write_text(
        json.dumps(parsed, indent=2), encoding="utf-8"
    )

    if parsed["judgments"]:
        Path("judgments.md").write_text(
            "\n\n---\n\n".join(parsed["judgments"]), encoding="utf-8"
        )
    else:
        Path("judgments.md").write_text(
            "# No judgments — zero unparsed items\n", encoding="utf-8"
        )

    print("autofeeder-fix-offload-parser: complete")
    print(f"  subject files : {len(parsed['subject_files'])}")
    print(f"  unparsed items: {len(parsed['unparsed'])}")
    if parsed["unparsed"]:
        print("  → unparsed segments written to judgments.md")


if __name__ == "__main__":
    main()
