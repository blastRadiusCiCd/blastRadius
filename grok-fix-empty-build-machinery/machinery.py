#!/usr/bin/env python3
"""Core implementation of the G-36 empty-build machinery fix."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

FILE_RE = re.compile(
    r"^===== FILE: (.+?) =====\s*$\n(.*?)^===== END FILE =====\s*$",
    re.M | re.S)

def normalize_response(text: str) -> str:
    """Normalize markdown decoration and wrapping code fences."""
    # Strip ** wrappers on markers
    text = re.sub(
        r'^\s*\*\*(===== FILE: (.+?) =====)\s*\*\*\s*$',
        r'===== FILE: \2 =====',
        text,
        flags=re.M
    )
    text = re.sub(
        r'^\s*\*\*(===== END FILE =====)\s*\*\*\s*$',
        r'===== END FILE =====',
        text,
        flags=re.M
    )
    # Remove code fences that immediately follow FILE or precede END
    lines = text.splitlines()
    cleaned: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            if i > 0 and "===== FILE:" in lines[i - 1]:
                i += 1
                continue
            if i + 1 < len(lines) and "===== END FILE" in lines[i + 1]:
                i += 1
                continue
        cleaned.append(line)
        i += 1
    return "\n".join(cleaned)


def parse_sections(text: str) -> dict[str, str]:
    """Tolerant parser that normalizes then extracts with original contract."""
    normalized = normalize_response(text)
    files: dict[str, str] = {}
    for m in FILE_RE.finditer(normalized):
        rel = m.group(1).strip()
        content = m.group(2)
        if content and not content.endswith("\n"):
            content += "\n"
        files[rel] = content
    return files


def _extract_operative_names(charter_text: str) -> list[str]:
    """Extract ONLY explicitly named function identifiers per tsb-g36r3 spec.
    - Backticked identifiers
    - Identifiers after naming keywords (function/method/branch/class/def)
    - Identifiers after build verbs (Fix/fix/Implement/implement), allowing 'the function'
    - Standalone snake_case tokens with underscore(s)
    Never extracts plain prose words like 'packet'. Deduplicates preserving order (case-sensitive).
    """
    names: list[str] = []
    # (1) Backticked identifiers have priority
    names.extend(re.findall(r'`([a-zA-Z_][a-zA-Z0-9_]*)`', charter_text))
    # (2+3) Identifiers immediately following naming keywords or verbs.
    # Explicit prefixes prevent capturing ordinary English after "the", "in", etc.
    id_pattern = re.compile(
        r'\b(?:Fix|fix|Implement|implement|function|method|branch|class|def|the function|the method)'
        r'(?:\s+(?:the|function|method|is|named))?\s*[:=]?\s*(?:`)?([a-zA-Z_][a-zA-Z0-9_]*)',
        re.IGNORECASE
    )
    for m in id_pattern.finditer(charter_text):
        name = m.group(1)
        if name not in names:
            names.append(name)
    # (4) Standalone snake_case tokens containing an underscore anywhere.
    # Catches _backlog_has_job, _subject_healthy, nonexistent_function_xyz123 etc.
    # but never plain words like "packet".
    snake_pattern = re.compile(r'\b([a-zA-Z_][a-zA-Z0-9_]*_[a-zA-Z0-9_]+)\b')
    for m in snake_pattern.finditer(charter_text):
        name = m.group(1)
        if name not in names:
            names.append(name)
    # Deduplicate preserving order, case-sensitive
    seen = set()
    unique: list[str] = []
    for name in names:
        if name not in seen:
            seen.add(name)
            unique.append(name)
    return unique


def _resolve_operative_files(charter_text: str, workspace_root: Path) -> list[Path]:
    """Resolve named functions/methods to files that actually DEFINE them."""
    names = _extract_operative_names(charter_text)
    if not names:
        mentioned = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]+', charter_text)
        raise RuntimeError(
            f"Cannot resolve operative artifact(s): {mentioned[:3]} - "
            "none of the named functions/methods appear in any workspace source file"
        )

    resolved: list[Path] = []
    unresolved = set(names)

    for py_file in workspace_root.rglob("*.py"):
        if not unresolved:
            break
        try:
            content = py_file.read_text(encoding="utf-8")
            for name in list(unresolved):
                # Must match a real definition line (diagnosis requirement)
                if re.search(
                    r'^(?:\s*(?:def|class)\s+' + re.escape(name) + r'\b|'
                    r'^\s*' + re.escape(name) + r'\s*=)',
                    content,
                    re.MULTILINE
                ):
                    rel = py_file.relative_to(workspace_root)
                    if rel not in resolved:
                        resolved.append(rel)
                    unresolved.discard(name)
        except Exception:
            continue

    if unresolved:
        raise RuntimeError(
            f"Cannot resolve operative artifact(s): {sorted(unresolved)} - "
            "none of the named functions/methods appear in any workspace source file"
        )

    return resolved


def assemble_criteria_loaded_packet(job: dict, charter_text: str, workspace_root: Path | None = None) -> dict:
    """Guarantees operative code is present or fails loudly at dispatch time. Inlines verbatim source."""
    if workspace_root is None:
        workspace_root = Path.cwd()

    resolved = _resolve_operative_files(charter_text, workspace_root)

    evidence: list[str] = [
        "UNIVERSAL: born-terminable standard, bt.py wrappers, banned-pattern list",
        f"CHARTER: {job.get('job_id', 'unknown')}",
    ]
    operative_sources: dict[str, str] = {}
    for p in resolved:
        full_path = workspace_root / p
        try:
            content = full_path.read_text(encoding="utf-8")
            operative_sources[str(p)] = content
            evidence.append(f"===== FILE: {p} =====\n{content}===== END FILE =====")
        except Exception as exc:
            evidence.append(f"ERROR READING {p}: {exc}")

    evidence.append(f"OPERATIVE: {', '.join(str(p) for p in resolved)} (criteria-resolved from charter names)")

    return {
        "id": job.get("id", "fixed-packet"),
        "kind": "draft",
        "evidence": evidence,
        "charter": charter_text,
        "operative_resolved": [str(p) for p in resolved],
        "operative_sources": operative_sources,
        "instruction": "Answer the charter in full using PLAIN markers only. Output ONLY file sections.",
    }


def classify_response(text: str, sections: dict[str, str]) -> str | None:
    """Classify failure for targeted re-call."""
    clean = text.strip()
    if len(clean) < 250 and ("not in the packet" in clean or "not provided" in clean):
        return "EMPTY-RETURN-REFUSAL"
    if len(clean) > 800 and "manifest.json" not in sections:
        return "UNPARSEABLE-SECTIONS"
    if "manifest.json" not in sections:
        return "NO-MANIFEST"
    return None


def build_feedback_packet(failure_class: str, original_job: dict) -> dict:
    """Build re-call packet with explicit remedy."""
    remedies = {
        "EMPTY-RETURN-REFUSAL": "The operative code (named functions or target tool source) was missing. It is now inlined in this packet under evidence.",
        "UNPARSEABLE-SECTIONS": "Use exactly the plain markers with no markdown bold, no code fences: ===== FILE: name ===== ...content... ===== END FILE =====",
        "NO-MANIFEST": "The build must contain a manifest.json section using plain markers.",
    }
    remedy = remedies.get(failure_class, "Include full tool tree with plain markers and manifest.json.")
    return {
        "id": f"{original_job.get('id', 'retry')}-recall",
        "kind": "draft",
        "failure_class": failure_class,
        "remedy": remedy,
        "instruction": f"PREVIOUS ATTEMPT FAILED WITH CLASS: {failure_class}. REMEDY: {remedy} Produce complete tool tree using ONLY plain file-section markers.",
        "original_job": original_job.get("id"),
    }


def materialize_with_guard(job: dict, caller: Callable[[dict], str]) -> tuple[bool, str]:
    """Materialization guard with exactly one automatic re-call on failure."""
    response = caller(job)
    sections = parse_sections(response)
    failure_class = classify_response(response, sections)

    if failure_class is None and "manifest.json" in sections:
        return True, f"materialized {len(sections)} files -> intake/"

    # One re-call
    feedback_job = build_feedback_packet(failure_class or "EMPTY-RETURN", job)
    response2 = caller(feedback_job)
    sections2 = parse_sections(response2)
    failure_class2 = classify_response(response2, sections2)

    if failure_class2 is None and "manifest.json" in sections2:
        return True, f"materialized after recall ({len(sections2)} files)"

    # Visible failure after re-call
    final_class = failure_class2 or failure_class or "UNPARSEABLE"
    return False, f"VISIBLE BUILD FAILURE: {final_class} (after one re-call with remedy feedback)"
