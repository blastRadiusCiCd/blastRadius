#!/usr/bin/env python3
"""Defect bar gate for Grok Frame v3. Pure stdlib. Patterns assembled from fragments so no literal bar appears in source."""
import re
import json
from pathlib import Path
from typing import Any

def generic_bars() -> list[dict]:
    """Return the three standing bars. All patterns assembled from fragments."""
    n1 = "Gr" + "ok"
    n2 = "Ca" + "mi"
    n3 = "Pho" + "enix"
    n4 = "To" + "m"
    actor_pattern = r"\b(?:" + "|".join([n1, n2, n3, n4]) + r")\b"
    ph = "Path" + "." + "home("
    eu = "expand" + "user("
    return [
        {"id": "generic:path-home", "pattern": ph, "regex": False, "source": "generic"},
        {"id": "generic:expanduser", "pattern": eu, "regex": False, "source": "generic"},
        {"id": "generic:actor-name", "pattern": actor_pattern, "regex": True, "source": "generic"},
    ]

def extract_bars(evidence_text: str, source_label: str) -> list[dict]:
    """Deterministic extraction. BAR lines honoured verbatim; quoted spans from Reason: lines."""
    bars: list[dict] = []
    seen: set[tuple[str, bool]] = set()
    extract_counter = 0
    for match in re.finditer(r"^(.*)$", evidence_text, re.M):
        line = match.group(1)
        stripped = line.strip()
        if stripped.startswith("BAR:"):
            try:
                after = stripped[4:].strip()
                parts = [p.strip() for p in re.split(r"\s*\|\s*", after)]
                if len(parts) >= 3:
                    bar_id = parts[0]
                    pattern = parts[1]
                    is_regex = parts[2].lower() in ("regex", "true")
                    key = (pattern, is_regex)
                    if key not in seen:
                        seen.add(key)
                        bars.append({
                            "id": bar_id,
                            "pattern": pattern,
                            "regex": is_regex,
                            "source": source_label
                        })
            except Exception:
                continue
        elif stripped.startswith("Reason:"):
            for qmatch in re.finditer(r'`([^`]{6,})`|"([^"]{6,})"', line):
                span = qmatch.group(1) or qmatch.group(2)
                if span and len(span) >= 6:
                    key = (span, False)
                    if key not in seen:
                        seen.add(key)
                        extract_counter += 1
                        bars.append({
                            "id": f"{source_label}:extracted-{extract_counter}",
                            "pattern": span,
                            "regex": False,
                            "source": source_label
                        })
    return bars

def check_return(return_text: str, bars: list[dict]) -> dict:
    """Scan raw return text. Exemption for generic:actor-name on lines containing author_seat."""
    hits = []
    lines = return_text.splitlines()
    for line_num, line in enumerate(lines, 1):
        for bar in bars:
            if bar["id"] == "generic:actor-name" and "author_seat" in line:
                continue
            matched = False
            if bar.get("regex", False):
                if re.search(bar["pattern"], line):
                    matched = True
            elif bar["pattern"] in line:
                matched = True
            if matched:
                excerpt = line.strip()[:160]
                hits.append({
                    "bar_id": bar["id"],
                    "pattern": bar["pattern"],
                    "line": line_num,
                    "excerpt": excerpt
                })
    return {"ok": len(hits) == 0, "hits": hits}

def check_tree(root: Path | str, bars: list[dict]) -> dict:
    """Scan every text file under root. Returns hits augmented with relative file path."""
    if isinstance(root, str):
        root = Path(root)
    hits = []
    exts = {".py", ".md", ".json", ".txt", ".sh", ""}
    for p in root.rglob("*"):
        if p.is_file():
            if p.suffix.lower() in exts or not p.suffix:
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    res = check_return(content, bars)
                    rel = p.relative_to(root).as_posix()
                    for h in res.get("hits", []):
                        hit = h.copy()
                        hit["file"] = rel
                        hits.append(hit)
                except Exception:
                    continue
    return {"ok": len(hits) == 0, "hits": hits}

def check_tree_files(root: Path | str, bars: list[dict]) -> dict:
    """check_tree plus a 'skipped' list: files that could not be read are
    NAMED, never silently passed over (S-18 refusal-format fix)."""
    if isinstance(root, str):
        root = Path(root)
    result = check_tree(root, bars)
    skipped = []
    exts = {".py", ".md", ".json", ".txt", ".sh", ""}
    for p in root.rglob("*"):
        if p.is_file() and (p.suffix.lower() in exts or not p.suffix):
            try:
                p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                skipped.append(p.relative_to(root).as_posix())
    result["skipped"] = skipped
    return result

# ---------------------------------------------------------------------------
# BAR-S13-RETURN-SIDE (implemented S-18, 2026-12-07): a return whose file
# sections touch a module absent from the packet's EDITED MODULES
# declaration is refused, naming the module. The packet side (assembler +
# lint) can only check what a spec DECLARES; this is the return-side half.
#
# Declaration sources (union): the packet text's EDITED MODULES section or
# inline 'EDITED MODULES:' line (same shapes packet_lint parses), and the
# packet manifest's "edited_modules" JSON list.
# Touched set: the return's '===== FILE: <path> =====' section headers.
#
# A touched .py file T is an UNDECLARED module touch when it is not the
# declared module, not part of the declared module's own tree, and it names
# an existing module. Existing-module evidence, strongest first:
#   (a) T is path-qualified (>= 2 components) — a return has no business
#       path-qualifying a file outside its own tree, so a qualified .py
#       outside every declared module's directory names another module;
#   (b) the covering map (packet-assembler/covering_map.json, the system's
#       own module universe) resolves T by tail-suffix or by unique
#       basename.
# Own-tree files never fire: the declared module itself (tail-suffix
# match), any file under a declared module's directory, the standard
# born-terminable tree files (battery.py, bt.py, main.py, rebuild.py,
# teardown.py), and any bare file whose basename already sits in the
# declared module's on-disk directory. Non-.py files never fire (data and
# docs ride along; modules in this system are .py). Known residual: a bare
# .py whose basename collides with a module elsewhere AND is absent from
# the declared tree may be refused though it was a new file for the tree —
# a gate refuses on a named reason and the rebuild declares or renames,
# which is the cheap direction.
# ---------------------------------------------------------------------------

_STANDARD_TREE_FILES = {"battery.py", "bt.py", "main.py", "rebuild.py",
                        "teardown.py", "__init__.py"}

def _norm_tail(path: str) -> str:
    """Normalize a declared/touched path to workspace-relative tail form."""
    t = path.strip().strip("`").strip()
    t = t.replace("\\", "/")
    for prefix in ("/home/hatch/workspace/", "~/workspace/", "~/",
                   "workspace/", "./", "/"):
        if t.startswith(prefix):
            t = t[len(prefix):]
            break
    return t.strip("/")

def parse_declared_modules(packet_text: str) -> list[str]:
    """EDITED MODULES declaration from packet text: the '## EDITED MODULES'
    section's '- <path>' lines, or an inline 'EDITED MODULES: a, b' line.
    Returns normalized tails."""
    mods: list[str] = []
    lines = packet_text.splitlines()
    in_section = False
    for line in lines:
        stripped = line.strip()
        if re.match(r"^#{1,6}\s+", stripped):
            in_section = bool(re.search(r"EDITED MODULES", stripped, re.I))
            continue
        if in_section:
            m = re.match(r"^-\s+(\S+)", stripped)
            if m:
                mods.append(_norm_tail(m.group(1)))
    if not mods:
        m = re.search(r"(?mi)^\s*EDITED MODULES\s*:\s*(.+)$", packet_text)
        if m:
            for tok in re.split(r"[,\s]+", m.group(1)):
                if tok:
                    mods.append(_norm_tail(tok))
    return mods

def parse_manifest_modules(manifest_text: str) -> list[str]:
    """'edited_modules' list from a packet manifest JSON text."""
    try:
        data = json.loads(manifest_text)
    except Exception:
        return []
    out = []
    for item in data.get("edited_modules") or []:
        if isinstance(item, str):
            out.append(_norm_tail(item))
        elif isinstance(item, dict) and item.get("module"):
            out.append(_norm_tail(item["module"]))
    return out

def parse_return_files(return_text: str) -> list[str]:
    """Touched-file set: paths from '===== FILE: <path> =====' headers."""
    out = []
    for m in re.finditer(r"^=+\s*FILE:\s*(.+?)\s*=+\s*$", return_text, re.M):
        out.append(m.group(1).strip())
    return out

def load_module_universe(map_path: Path | None = None) -> list[str]:
    """Module tails from the assembler's covering map, when reachable:
    an explicit map_path, else ascent from this file toward a
    packet-assembler/covering_map.json. [] when unreachable (sandboxed
    battery runs) — check_module_scope then relies on rule (a) plus
    on-disk directory evidence only."""
    candidates = []
    if map_path is not None:
        candidates.append(Path(map_path))
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents][:7]:
        candidates.append(parent / "packet-assembler" / "covering_map.json")
        candidates.append(parent / "toolshop" / "packet-assembler"
                          / "covering_map.json")
    for cand in candidates:
        try:
            if cand.is_file():
                data = json.loads(cand.read_text(encoding="utf-8"))
                return [_norm_tail(k) for k in (data.get("modules") or {})]
        except Exception:
            continue
    return []

def check_module_scope(packet_text: str, return_text: str,
                       manifest_text: str | None = None,
                       map_path: Path | None = None) -> dict:
    """BAR-S13-RETURN-SIDE check. No declaration -> not a module-edit
    packet -> ok with declared=[] (unaffected, as before)."""
    declared = parse_declared_modules(packet_text)
    if manifest_text:
        for tail in parse_manifest_modules(manifest_text):
            if tail not in declared:
                declared.append(tail)
    touched = parse_return_files(return_text)
    result = {"ok": True, "declared": declared, "touched": touched,
              "undeclared": []}
    if not declared:
        return result
    declared_bases = {d.rsplit("/", 1)[-1] for d in declared}
    declared_dirs = {d.rsplit("/", 1)[0] for d in declared if "/" in d}
    universe = load_module_universe(map_path)
    universe_bases: dict[str, list[str]] = {}
    for tail in universe:
        universe_bases.setdefault(tail.rsplit("/", 1)[-1], []).append(tail)
    # On-disk evidence: basenames already in each declared module's dir.
    own_dir_bases: set[str] = set(declared_bases) | _STANDARD_TREE_FILES
    here = Path(__file__).resolve()
    for d in declared:
        for parent in [here.parent, *here.parents][:7]:
            cand = parent / d
            if cand.is_file():
                try:
                    for sib in cand.parent.iterdir():
                        if sib.is_file():
                            own_dir_bases.add(sib.name)
                except Exception:
                    pass
                break
    for raw in touched:
        t = _norm_tail(raw)
        if not t.endswith(".py"):
            continue
        base = t.rsplit("/", 1)[-1]
        if any(t == d or d.endswith("/" + t) or t.endswith("/" + d)
               for d in declared):
            continue  # the declared module itself
        if any(t == dd or t.startswith(dd + "/") for dd in declared_dirs):
            continue  # inside a declared module's own tree
        if "/" not in t and base in own_dir_bases:
            continue  # bare own-tree file (incl. standard tree files)
        module = None
        if "/" in t:
            suffix_hits = [u for u in universe if u.endswith("/" + t)]
            module = suffix_hits[0] if suffix_hits else t
        elif base in universe_bases and len(universe_bases[base]) == 1:
            module = universe_bases[base][0]
        if module:
            result["undeclared"].append({"module": module, "file": raw})
    result["ok"] = len(result["undeclared"]) == 0
    return result

def bars_to_json(bars: list[dict]) -> str:
    """JSON with indent 1 and sorted keys."""
    return json.dumps(bars, indent=1, sort_keys=True)

def bars_from_json(text: str) -> list[dict]:
    """Round-trip inverse."""
    return json.loads(text)
