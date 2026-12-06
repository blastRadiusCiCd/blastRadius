#!/usr/bin/env python3
"""Packet evidence assembly for toolshop-backlog build manifests.

W20 root cause (2026-12-05): 29 backlog jobs parked with "build result
not materializable: no manifest.json file section (0 sections found)".
Every one of the 29 feeder responses was a one-line stop: the packet
rules say "reason only over what this packet contains; if something the
task needs is not in the packet, say so in one line and stop" — and the
packet contained ONLY the charter. The material the charters require was
never inlined:

  - the born-terminable standard + bt.py + the canonical
    teardown/rebuild/presence wrappers (cited as missing by ~20 of 29),
  - files the charter names by basename or by workspace-relative path
    (cited by the pbi-keep jobs), and source/spec files referenced by path.

build_manifest() shipped subject.evidence = [] for every job. This
module computes the evidence list at dispatch time:

  1. UNIVERSAL attachments — the born-terminable standard, bt.py and
     the canonical wrapper trio, on every toolshop-backlog build.
  2. NAMED files — every file the charter text (plus the job's own
     description / build case) names by basename (SPEC-999.md,
     foo.py ...) or by workspace-relative path
     (toolshop/..., agent-system-notes/...), resolved against the
     workspace: exact relative path first, then a bounded basename
     search (deterministic, sorted; heavy/generated trees skipped).

Caps keep the packet sane: at most MAX_FILES evidence files and
MAX_TOTAL_CHARS of evidence body; the feeder assembler additionally
caps the whole packet and truncates evidence largest-first.

Stdlib only. Pure function of (job, charter_text) + the workspace
tree; no writes.
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path


def _workspace_root():
    for p in Path(__file__).resolve().parents:
        if (p/"toolshop").is_dir() and (p/"agent-system-notes").is_dir():
            return p
    return Path(__file__).resolve().parents[2]


WS = _workspace_root()

UNIVERSAL = [
    "agent-system-notes/born-terminable-STANDARD.md",
    "toolshop/born-terminable/bt.py",
    "toolshop/born-terminable/teardown.py",
    "toolshop/born-terminable/rebuild.py",
    "toolshop/born-terminable/presence.json",
]

SEARCH_ROOTS = ["agent-system-notes", "toolshop"]
SKIP_DIRS = {
    "__pycache__", ".git", "node_modules", "results", "evidence",
    "bootcamp", "intake", "staging", "chunks", "corpus-real", "build",
    "versions", "state",
}
MAX_FILES = 10
MAX_TOTAL_CHARS = 160_000

# Deliverable-shaped names: charters name these as OUTPUTS of the
# build, not inputs. Resolving them by basename attaches random
# same-named files from other trees as false evidence — never do it.
GENERIC_BASENAMES = {
    "readme.md", "battery.py", "manifest.json", "presence.json",
    "teardown.py", "rebuild.py", "entry.py", "main.py",
    "result.json", "state.json", "index.md", "log.md",
    # REGISTRY.json: charters name it as the artifact the pipeline
    # updates / the presence entry describes — never as build input.
    "registry.json",
}

_BASENAME_RE = re.compile(
    r"\b([A-Za-z0-9][A-Za-z0-9._-]*\.(?:md|py|json|txt|acl|tsv))\b")
_RELPATH_RE = re.compile(
    r"\b((?:toolshop|agent-system-notes)/[A-Za-z0-9._/-]+"
    r"\.(?:md|py|json|txt|acl|tsv))\b")


def _basename_index():
    """basename -> sorted workspace-relative paths, bounded walk."""
    idx = {}
    for root in SEARCH_ROOTS:
        base = WS / root
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames
                                 if d not in SKIP_DIRS)
            for fn in sorted(filenames):
                rel = str((Path(dirpath) / fn).relative_to(WS))
                idx.setdefault(fn, []).append(rel)
    for v in idx.values():
        v.sort()
    return idx


def collect_evidence(job, charter_text, ws=None):
    """Return the evidence path list (workspace-relative) for a
    job's feeder manifest. `ws` overrides the workspace root (battery).
    """
    global WS
    real_ws = WS
    if ws is not None:
        WS = Path(ws)
    try:
        return _collect(job, charter_text or "")
    finally:
        WS = real_ws


def resolvable_named(job, charter_text, ws=None):
    """The requirement set for the evidence guard (W20 prevention):
    every workspace-relative path the job/charter text NAMES that
    actually resolves on disk — relpaths verbatim, basenames via the
    same bounded index _collect uses (first hit), except basenames
    named via a canonical relpath, which are carried by that path
    and never substituted from another tree. The set mirrors
    _collect's caps and hash dedupe: a dispatch packet is required
    to carry only what the assembler can deliver (the uncapped set
    produced an undeliverable demand and a false EVG refusal,
    tsb-manual-20261205200414, 2026-12-05)."""
    global WS
    real_ws = WS
    if ws is not None:
        WS = Path(ws)
    try:
        return _resolvable_named(job, charter_text or "")
    finally:
        WS = real_ws


def _resolvable_named(job, charter_text):
    texts = [charter_text,
             str(job.get("description") or "")]
    rec = job.get("referral")
    if isinstance(rec, dict):
        texts.append(str(rec.get("build_case") or ""))
        texts.append(str(rec.get("summary") or ""))
    blob = "\n".join(texts)

    # Cap/dedupe simulation, mirroring _collect's add() exactly
    # (universals first, then relpaths, then basenames): the guard's
    # requirement set must never exceed what the packet assembler
    # can deliver. Before this mirror, resolvable_named was uncapped
    # while _collect silently dropped over-cap files — the guard
    # demanded an 82K same-named substitute file the assembler could
    # never attach, a deterministic EVG refusal
    # (tsb-manual-20261205200414, 2026-12-05).
    count, total, seen_hashes = 0, 0, set()

    def fits(rel):
        nonlocal count, total
        p = WS / rel
        if count >= MAX_FILES or not p.is_file():
            return False
        try:
            size = p.stat().st_size
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            return False
        if digest in seen_hashes or total + size > MAX_TOTAL_CHARS:
            return False
        seen_hashes.add(digest)
        count += 1
        total += size
        return True

    for u in UNIVERSAL:
        fits(u)

    out = []
    for rel in sorted(set(_RELPATH_RE.findall(blob))):
        rel = rel.rstrip(".,;:")
        if (WS / rel).is_file() and rel not in out and fits(rel):
            out.append(rel)
    named = sorted(b for b in set(_BASENAME_RE.findall(blob))
                   if b.lower() not in GENERIC_BASENAMES)
    if named:
        idx = _basename_index()
        # Mirror _collect: a basename already carried under a
        # canonical path (a universal, or a relpath named verbatim)
        # is satisfied — never demand a second same-named copy.
        # A basename named via ANY relpath in the text — resolving
        # locally or not (e.g. a ymfm-side target named by its
        # canonical path) — is carried by that path; never
        # substitute a same-named file from another tree.
        carried = {Path(p).name for p in out}
        carried |= {Path(u).name for u in UNIVERSAL}
        carried |= {Path(r.rstrip(".,;:")).name
                    for r in _RELPATH_RE.findall(blob)}
        for base in named:
            if base in carried:
                continue
            hits = idx.get(base) or []
            if hits and hits[0] not in out and fits(hits[0]):
                out.append(hits[0])
    return sorted(out)


def _collect(job, charter_text):
    texts = [charter_text,
             str(job.get("description") or "")]
    rec = job.get("referral")
    if isinstance(rec, dict):
        texts.append(str(rec.get("build_case") or ""))
        texts.append(str(rec.get("summary") or ""))
    blob = "\n".join(texts)

    picked, total = [], 0
    seen_hashes = set()

    def add(rel):
        nonlocal total
        if rel in picked or len(picked) >= MAX_FILES:
            return
        p = WS / rel
        if not p.is_file():
            return
        try:
            size = p.stat().st_size
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError:
            return
        if digest in seen_hashes:
            return  # same content already attached under another path
        if total + size > MAX_TOTAL_CHARS:
            return
        picked.append(rel)
        seen_hashes.add(digest)
        total += size

    # 1. universal attachments, in order
    for rel in UNIVERSAL:
        add(rel)

    # 2a. workspace-relative paths named in the text
    for rel in sorted(set(_RELPATH_RE.findall(blob))):
        add(rel.rstrip(".,;:"))

    # 2b. basenames named in the text
    named = sorted(b for b in set(_BASENAME_RE.findall(blob))
                   if b.lower() not in GENERIC_BASENAMES)
    if named:
        idx = _basename_index()
        # A basename named via a canonical relpath is carried by
        # that path — if the path does not resolve in this tree
        # (e.g. it names a ymfm-side target), never substitute a
        # same-named file from another tree as evidence.
        relpath_bases = {Path(r.rstrip(".,;:")).name
                         for r in _RELPATH_RE.findall(blob)}
        for base in named:
            if base in relpath_bases:
                continue  # carried by its named path (see 2a)
            if any(Path(p).name == base for p in picked):
                continue  # already attached under its canonical path
            hits = idx.get(base) or []
            if hits:
                add(hits[0])
    return picked
