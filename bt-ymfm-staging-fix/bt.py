#!/usr/bin/env python3
"""Born-Terminable engine — the one factor for presence, teardown,
rebuild, and cycle-test verdicts (toolshop rule: plumbing may
duplicate; verdicts may not).

Standard: ~/workspace/agent-system-notes/born-terminable-STANDARD.md

A born-terminable tool ships, beside its intake manifest.json:
  presence.json   machine-readable presence manifest (the DR entry)
  teardown.py     thin wrapper: `bt.py teardown <tool_dir>`
  rebuild.py      thin wrapper: `bt.py rebuild <tool_dir>`

presence.json schema (v1):
{
  "tool": "<id, must equal folder name>",
  "version": 1,
  "inventory_classes": ["<DR inventory class>", ...],
  "artifacts": [
    {
      "id": "<stable id, unique in tool>",
      "kind": "file|directory|log|cron_step|hook|shared_entry|
               registry_entry|external_object|launcher",
      "path": "<may use {home} {workspace} {toolshop} {asn} tokens;
               globs allowed only when 'residue': true>",
      "own": true|false,          # teardown acts only on owned
      "teardown": "remove|sever|archive|leave-inert",
      "archive_to": "<token path, required when teardown=archive>",
      "marker": "<substring, required for sever of cron_step/hook>",
      "line": "<exact line, required for rebuild of cron_step/hook>",
      "rebuild": {"method": "payload|recreate|re-register|none"},
      "state_class": "rides_along|archive_only|disposable",
      "depends_on": ["<tool>/<artifact-id>", ...],
      "note": "<free text>"
    }
  ]
}

Token roots resolve against BT_ROOT when set (sandbox), else the real
home: {home}=~/, {workspace}=~/workspace, {toolshop}=~/workspace/
toolshop, {asn}=~/workspace/agent-system-notes. cron_step/hook targets
resolve through BT_CRON_BODY (a file standing in for the cron body)
in sandbox; in production the sever/re-register is executed by the
cron body's owner using the declared marker/line — the manifest is
the contract either way (fidelity limit, disclosed in the standard).

Engine v2 (2026-11-29, boot-camp-per-lane): the cycle sandbox layout
mirrors production exactly ({toolshop} lives under {home}/workspace,
so home-relative lookups a battery makes — e.g. expanduser(
"~/workspace/toolshop/...") — land on the same files token paths
name), and the cycle STAGES the candidate's declared dependencies
into the sandbox before the build: unowned shared_entry artifacts
and depends_on references are copied in at their token paths; a
shared entry inside a sibling tool's tree stages that tool's whole
tree; staging the toolshop REGISTRY stages every tree it registers
(the registry is a declaration, and its entries are dependencies).
v1 staged only the candidate's own tree, which failed any tool
whose battery exercises shared state (feed-sentinel's router cases,
factory-sync's registry-driven pack — Tier-1 retrofit, class c).
Each cycle runs in its own mkdtemp sandbox with its own BT_ROOT, so
concurrent cycles (one per boot-camp lane) cannot see each other's
trees.

Subcommands:
  validate <tool_dir>            schema/ownership problems, JSON out
  teardown <tool_dir>            execute teardown for owned artifacts
  rebuild  <tool_dir>            execute rebuild for owned artifacts
  cycle    <tool_dir>            sandboxed build->battery->teardown->
                                 scan->rebuild->battery, JSON report
  inventory                      regenerate the DR inventory's
                                 generated entries from all presence
                                 manifests in the toolshop

Stdlib only. Exit 0 = success / no problems; 1 = problems / failure.
"""
import glob as globmod
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home()
WS = HOME / "workspace"
TS = WS / "toolshop"
ASN = WS / "agent-system-notes"
INVENTORY = ASN / "fleet" / "disaster-recovery" / "dr-phone-presence-inventory.json"

KINDS = {"file", "directory", "log", "cron_step", "hook", "shared_entry",
         "registry_entry", "external_object", "launcher"}
TEARDOWNS = {"remove", "sever", "archive", "leave-inert"}
REBUILD_METHODS = {"payload", "recreate", "re-register", "none"}
STATE_CLASSES = {"rides_along", "archive_only", "disposable"}
TOKENS = ("{home}", "{workspace}", "{toolshop}", "{asn}")


# ---------------------------------------------------------------- roots

def roots():
    """Token roots. BT_ROOT sandboxes every root under one directory.
    v2 layout mirrors production: {toolshop} is {home}/workspace/
    toolshop, exactly as on the real machine, so a battery resolving
    ~/workspace/toolshop/... via HOME finds the staged token tree."""
    bt = os.environ.get("BT_ROOT")
    if bt:
        home = Path(bt) / "home"
        return {"{home}": home, "{workspace}": home / "workspace",
                "{toolshop}": home / "workspace" / "toolshop",
                "{asn}": home / "workspace" / "agent-system-notes"}
    return {"{home}": HOME, "{workspace}": WS, "{toolshop}": TS, "{asn}": ASN}


REAL_ROOTS = {"{home}": HOME, "{workspace}": WS, "{toolshop}": TS,
              "{asn}": ASN}


def resolve_with(path, rmap):
    out = path
    for tok, root in rmap.items():
        out = out.replace(tok, str(root))
    return out


def load_staging_manifest(tool_dir):
    """Load+validate staging-manifest.json. Any problem -> RuntimeError
    (never silent absent)."""
    p = Path(tool_dir) / "staging-manifest.json"
    if not p.is_file():
        return None
    try:
        manifest = json.loads(p.read_text(encoding="utf-8"))
        for k in ("tool", "source_host", "source_path", "staged_file", "sha256"):
            if k not in manifest:
                raise ValueError(f"missing required key '{k}'")
        if manifest["source_host"] != "ymfm":
            raise ValueError("source_host must be 'ymfm'")
        if not isinstance(manifest["sha256"], str) or len(manifest["sha256"]) != 64:
            raise ValueError("sha256 must be 64-character hex string")
        return manifest
    except Exception as e:
        raise RuntimeError(f"staging-manifest.json invalid: {e}") from e


def fetch_ymfm_canonical(manifest):
    """Host-side (real HOME) fetch via fleet door. Verifies sha256."""
    door_path = os.environ.get("BT_YMFM_DOOR")
    if door_path:
        door = Path(door_path)
    else:
        door = REAL_ROOTS["{asn}"] / "fleet" / "ymfm" / "ymfm-ssh.sh"
    if not door.is_file():
        raise RuntimeError(f"ymfm door not found: {door}")
    cmd = [str(door), "cat", manifest["source_path"]]
    fetch_env = dict(os.environ)
    fetch_env["HOME"] = str(HOME)
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=120,
                                env=fetch_env, check=True)
        content = result.stdout
        if hashlib.sha256(content).hexdigest() != manifest["sha256"]:
            raise RuntimeError("sha256 mismatch after fetch")
        return content
    except subprocess.CalledProcessError as e:
        err = (e.stderr.decode("utf-8", errors="replace") if e.stderr
               else str(e))
        raise RuntimeError(f"door fetch failed: {err}") from e
    except Exception as e:
        raise RuntimeError(f"ymfm fetch failed: {e}") from e


def stage_dependencies(pres, cand_name, tool_dir=None):
    """Copy declared dependencies into sandbox. Now supports ymfm
    canonicals via staging-manifest.json when phone source is absent.
    Returns (staged_list, ymfm_env_mapping)."""
    sb = roots()
    staged = []
    staged_trees = set()
    ymfm_env = {}

    manifest = None
    if tool_dir:
        try:
            manifest = load_staging_manifest(tool_dir)
        except Exception as e:
            staged.append(f"staging-failure:{e}")

    def stage_tool_tree(tool):
        if tool == cand_name or tool in staged_trees:
            return
        src, dst = TS / tool, sb["{toolshop}"] / tool
        if src.is_dir() and not dst.exists():
            shutil.copytree(src, dst,
                            ignore=shutil.ignore_patterns("__pycache__"))
            staged_trees.add(tool)
            staged.append(f"tool-tree:{tool}")

    def stage_path(path):
        if not path or not any(t in path for t in TOKENS):
            return
        src = Path(resolve_with(path, REAL_ROOTS))
        dst = Path(resolve_with(path, sb))
        try:
            rel = src.relative_to(TS)
        except ValueError:
            rel = None
        if rel is not None and rel.parts:
            if rel.parts[0] == cand_name:
                return
            if len(rel.parts) >= 2 and (TS / rel.parts[0]).is_dir():
                stage_tool_tree(rel.parts[0])
                return
        if not src.exists():
            if (manifest and manifest.get("source_host") == "ymfm" and
                    manifest.get("staged_file") == src.name and
                    (path.endswith(manifest.get("staged_file", "")) or
                     path == manifest.get("staged_file"))):
                try:
                    content = fetch_ymfm_canonical(manifest)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(content)
                    staged.append(f"ymfm-staged:{path}")
                    tool = manifest["tool"]
                    env_key = re.sub(r'[^A-Z0-9]', '_', tool.upper()) + "_SRC"
                    ymfm_env[env_key] = str(dst)
                    return
                except Exception as e:
                    staged.append(f"staging-failure:{e}")
                    return
            staged.append(f"absent:{path}")
            return
        if dst.exists():
            return
        if src.is_dir():
            shutil.copytree(src, dst,
                            ignore=shutil.ignore_patterns("__pycache__"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        staged.append(f"path:{path}")
        if src.name == "REGISTRY.json" and src.parent == TS:
            try:
                reg = json.loads(src.read_text(encoding="utf-8"))
            except Exception:
                return
            for branch in reg.get("branches", {}).values():
                for e in branch:
                    tref = (e.get("tool") or "").split("/")[0]
                    if tref:
                        stage_tool_tree(tref)

    for a in pres["artifacts"]:
        if not a.get("own") and a["kind"] in ("file", "directory",
                                              "shared_entry"):
            stage_path(a.get("path", ""))
        for dep in a.get("depends_on") or []:
            if "/" not in dep:
                continue
            dtool, dart = dep.split("/", 1)
            stage_tool_tree(dtool)
            dpres, _ = load_presence(TS / dtool)
            if dpres:
                for da in dpres["artifacts"]:
                    if da.get("id") == dart:
                        stage_path(da.get("path", ""))
    return staged, ymfm_env


def resolve(path):
    r = roots()
    out = path
    for tok, root in r.items():
        out = out.replace(tok, str(root))
    return out


def cron_body_path():
    p = os.environ.get("BT_CRON_BODY")
    return Path(p) if p else None


# ---------------------------------------------------------------- schema

def load_presence(tool_dir):
    p = Path(tool_dir) / "presence.json"
    if not p.is_file():
        return None, [f"presence.json missing in {tool_dir}"]
    try:
        return json.loads(p.read_text(encoding="utf-8")), []
    except Exception as e:
        return None, [f"presence.json unparseable: {e}"]


def validate(tool_dir, name=None):
    """Returns a list of problems (empty = valid). Reject-class.
    name: expected tool id (defaults to the folder name; the pipeline
    validates candidates inside a work/ subfolder and passes it)."""
    tool_dir = Path(tool_dir)
    pres, problems = load_presence(tool_dir)
    if pres is None:
        return problems
    name = name or tool_dir.name
    if pres.get("tool") != name:
        problems.append(f"presence tool '{pres.get('tool')}' != folder '{name}'")
    if pres.get("version") != 1:
        problems.append("presence version must be 1")
    if not pres.get("inventory_classes"):
        problems.append("inventory_classes missing/empty")
    arts = pres.get("artifacts")
    if not isinstance(arts, list) or not arts:
        problems.append("artifacts missing/empty")
        return problems
    seen = set()
    for a in arts:
        aid = a.get("id")
        if not aid or aid in seen:
            problems.append(f"artifact id missing/duplicated: {aid}")
        seen.add(aid)
        kind = a.get("kind")
        if kind not in KINDS:
            problems.append(f"{aid}: kind '{kind}' not in {sorted(KINDS)}")
        td = a.get("teardown")
        if td not in TEARDOWNS:
            problems.append(f"{aid}: teardown '{td}' not in {sorted(TEARDOWNS)}")
        rb = (a.get("rebuild") or {}).get("method")
        if rb not in REBUILD_METHODS:
            problems.append(f"{aid}: rebuild.method '{rb}' invalid")
        sc = a.get("state_class", "disposable")
        if sc not in STATE_CLASSES:
            problems.append(f"{aid}: state_class '{sc}' invalid")
        path = a.get("path", "")
        if not path:
            problems.append(f"{aid}: path missing")
        elif kind in ("file", "directory", "log", "shared_entry"):
            if not any(t in path for t in TOKENS) and not path.startswith("/"):
                problems.append(f"{aid}: path '{path}' has no root token")
            if "*" in path and not a.get("residue"):
                problems.append(f"{aid}: glob path requires 'residue': true")
        if td == "archive" and not a.get("archive_to"):
            problems.append(f"{aid}: teardown=archive requires archive_to")
        if td == "sever" and kind in ("cron_step", "hook") and not a.get("marker"):
            problems.append(f"{aid}: sever of {kind} requires marker")
        if rb == "re-register" and not a.get("line"):
            problems.append(f"{aid}: rebuild re-register requires line")
        if a.get("own") and td == "leave-inert" and kind not in (
                "shared_entry", "external_object"):
            problems.append(f"{aid}: owned artifact cannot be leave-inert "
                            "(only shared/external presence may be)")
        if not a.get("own") and td in ("remove", "archive"):
            problems.append(f"{aid}: unowned artifact cannot be removed/"
                            "archived by this tool (single-owner rule)")
    return problems


def presence_hash(tool_dir):
    p = Path(tool_dir) / "presence.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


# ---------------------------------------------------------------- actions

def _sever_file(path, marker):
    f = Path(path)
    if not f.is_file():
        return "absent"
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    kept = [ln for ln in lines if marker not in ln]
    if len(kept) == len(lines):
        return "no-match"
    f.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    return "severed"


def _register_file(path, line):
    f = Path(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    existing = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
    if line in existing.splitlines():
        return "already-present"
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return "registered"


def do_teardown(tool_dir):
    pres, problems = load_presence(tool_dir)
    if pres is None:
        return {"ok": False, "problems": problems, "actions": []}
    actions = []
    for a in pres["artifacts"]:
        if not a.get("own"):
            continue
        td, kind = a["teardown"], a["kind"]
        if td == "leave-inert":
            actions.append({"id": a["id"], "action": "leave-inert"})
            continue
        if kind in ("cron_step", "hook"):
            body = cron_body_path()
            if body is None:
                actions.append({"id": a["id"], "action": "sever",
                                "result": "deferred: no BT_CRON_BODY "
                                          "(production sever is executed "
                                          "by the cron body's owner)"})
            else:
                actions.append({"id": a["id"], "action": "sever",
                                "result": _sever_file(body, a["marker"])})
            continue
        if kind in ("registry_entry", "external_object"):
            actions.append({"id": a["id"], "action": td,
                            "result": "declared-only kind; no local action"})
            continue
        target = resolve(a["path"])
        targets = sorted(globmod.glob(target)) if a.get("residue") else [target]
        for t in targets:
            p = Path(t)
            if td == "remove":
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                elif p.exists():
                    p.unlink()
                actions.append({"id": a["id"], "action": "remove", "path": t,
                                "result": "removed" if not p.exists() else "FAILED"})
            elif td == "archive":
                dest = Path(resolve(a["archive_to"]))
                if p.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists():
                        dest = dest.with_name(dest.name + f".{int(time.time())}")
                    shutil.move(str(p), str(dest))
                    actions.append({"id": a["id"], "action": "archive",
                                    "path": t, "result": f"archived->{dest}"})
                else:
                    actions.append({"id": a["id"], "action": "archive",
                                    "path": t, "result": "absent"})
            elif td == "sever":
                actions.append({"id": a["id"], "action": "sever",
                                "result": _sever_file(p, a.get("marker", ""))})
    ok = all(x.get("result") != "FAILED" for x in actions)
    return {"ok": ok, "actions": actions}


def do_rebuild(tool_dir, payload_src=None):
    """Rebuild owned artifacts. payload_src: a tree whose copy restores
    'payload'-method artifacts (defaults to the tool's own directory —
    in production the payload IS the promoted tree / versions archive)."""
    pres, problems = load_presence(tool_dir)
    if pres is None:
        return {"ok": False, "problems": problems, "actions": []}
    actions = []
    for a in pres["artifacts"]:
        if not a.get("own"):
            continue
        method = (a.get("rebuild") or {}).get("method")
        kind = a["kind"]
        if method == "none":
            actions.append({"id": a["id"], "action": "none"})
            continue
        if kind in ("cron_step", "hook") or method == "re-register":
            body = cron_body_path()
            if body is None:
                actions.append({"id": a["id"], "action": "re-register",
                                "result": "deferred: no BT_CRON_BODY "
                                          "(production registration is "
                                          "executed by the cron body's "
                                          "owner)"})
            else:
                actions.append({"id": a["id"], "action": "re-register",
                                "result": _register_file(body, a["line"])})
            continue
        if kind in ("registry_entry", "external_object"):
            actions.append({"id": a["id"], "action": method,
                            "result": "declared-only kind; no local action"})
            continue
        target = Path(resolve(a["path"]))
        if method == "payload":
            src = Path(payload_src) if payload_src else Path(tool_dir)
            if a["path"].rstrip("/").endswith("/" + pres["tool"]) or \
               a["path"].rstrip("/") == "{toolshop}/" + pres["tool"]:
                if not target.exists():
                    shutil.copytree(src, target,
                                    ignore=shutil.ignore_patterns("__pycache__"))
                actions.append({"id": a["id"], "action": "payload",
                                "path": str(target), "result": "restored"
                                if target.exists() else "FAILED"})
            else:
                actions.append({"id": a["id"], "action": "payload",
                                "path": str(target),
                                "result": "part of tool payload tree"})
        elif method == "recreate":
            if kind == "directory":
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch(exist_ok=True)
            actions.append({"id": a["id"], "action": "recreate",
                            "path": str(target),
                            "result": "created" if target.exists() else "FAILED"})
    ok = all(x.get("result") != "FAILED" for x in actions)
    return {"ok": ok, "actions": actions}


# ---------------------------------------------------------------- scanning

def snapshot(root):
    """Map relpath -> (size, sha256[:16]) for every file under root."""
    root = Path(root)
    out = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if p.is_file():
            try:
                h = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                out[str(p.relative_to(root))] = (p.stat().st_size, h)
            except OSError:
                pass
    return out


def owned_absent(tool_dir, pres=None):
    """Post-teardown assertion: every owned, non-deferred artifact gone.
    Pass pres= when teardown may have removed the manifest itself."""
    if pres is None:
        pres, _ = load_presence(tool_dir)
    remnants = []
    for a in pres["artifacts"]:
        if not a.get("own") or a["teardown"] == "leave-inert":
            continue
        kind = a["kind"]
        if kind in ("cron_step", "hook"):
            body = cron_body_path()
            if body and body.is_file() and a.get("marker") in \
                    body.read_text(encoding="utf-8", errors="replace"):
                remnants.append({"id": a["id"], "where": "cron body"})
            continue
        if kind in ("registry_entry", "external_object"):
            continue
        target = resolve(a["path"])
        targets = sorted(globmod.glob(target)) if a.get("residue") else [target]
        for t in targets:
            if Path(t).exists():
                remnants.append({"id": a["id"], "path": t})
    return remnants


def owned_present(tool_dir, pres=None):
    if pres is None:
        pres, _ = load_presence(tool_dir)
    missing = []
    for a in pres["artifacts"]:
        if not a.get("own"):
            continue
        if (a.get("rebuild") or {}).get("method") == "none":
            continue
        kind = a["kind"]
        if kind in ("cron_step", "hook"):
            body = cron_body_path()
            if body and body.is_file():
                if a.get("line") not in body.read_text(
                        encoding="utf-8", errors="replace").splitlines():
                    missing.append({"id": a["id"], "where": "cron body"})
            continue
        if kind in ("registry_entry", "external_object"):
            continue
        if a.get("residue"):
            continue
        if not Path(resolve(a["path"])).exists():
            missing.append({"id": a["id"], "path": a["path"]})
    return missing


# ---------------------------------------------------------------- cycle

CASE_LINE = re.compile(r"^(PASS|FAIL)\s+(.+)$|^CASE\s+(\S+)\s+(PASS|FAIL)")


def battery_vector(tool_dir, env_extra):
    env = dict(os.environ)
    env.update(env_extra)
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    proc = subprocess.run([sys.executable, "battery.py"], cwd=str(tool_dir),
                          capture_output=True, text=True, env=env,
                          timeout=300)
    vector = []
    for line in (proc.stdout + proc.stderr).splitlines():
        m = CASE_LINE.match(line.strip())
        if m:
            if m.group(3):
                vector.append((m.group(3), m.group(4)))
            else:
                vector.append((m.group(2).strip(), m.group(1)))
    return {"rc": proc.returncode, "vector": vector,
            "tail": (proc.stdout + proc.stderr)[-500:]}


def cycle(tool_dir, name=None):
    """Sandboxed cycle test. Returns (ok, report dict).

    Failure taxonomy (cycle pass): a teardown-incomplete,
    b rebuild-incomplete, c rebuilt-but-broken,
    d battery-nondeterminism, s setup/schema.
    """
    tool_dir = Path(tool_dir).resolve()
    report = {"tool": name or tool_dir.name, "started": time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    problems = validate(tool_dir, name)
    if problems:
        report.update({"ok": False, "class": "s", "problems": problems})
        return False, report
    if not (tool_dir / "battery.py").is_file():
        report.update({"ok": False, "class": "s",
                       "problems": ["battery.py missing"]})
        return False, report
    sandbox = Path(tempfile.mkdtemp(prefix="bt-cycle-"))
    report["sandbox"] = str(sandbox)
    try:
        sb = {"{home}": sandbox / "home",
              "{workspace}": sandbox / "home" / "workspace",
              "{toolshop}": sandbox / "home" / "workspace" / "toolshop",
              "{asn}": sandbox / "home" / "workspace" /
              "agent-system-notes"}
        for p in sb.values():
            p.mkdir(parents=True, exist_ok=True)
        cron_body = sandbox / "cron-body.txt"
        cron_body.write_text("# sandbox stand-in for the keep-working "
                             "cron body\n", encoding="utf-8")
        env = {"BT_ROOT": str(sandbox), "BT_CRON_BODY": str(cron_body),
               "HOME": str(sb["{home}"])}
        os.environ.update(env)
        pres, _ = load_presence(tool_dir)
        sb_tool = sb["{toolshop}"] / (name or tool_dir.name)

        def snap():
            return snapshot(sandbox)

        pre = snap()
        report["engine"] = "v2"
        staged, ymfm_env_extra = stage_dependencies(
            pres, name or tool_dir.name, str(tool_dir))
        env.update(ymfm_env_extra)
        os.environ.update(ymfm_env_extra)
        report["staged_dependencies"] = staged
        shutil.copytree(tool_dir, sb_tool,
                        ignore=shutil.ignore_patterns("__pycache__"))
        rb1 = do_rebuild(sb_tool, payload_src=tool_dir)
        report["build"] = rb1
        miss = owned_present(sb_tool, pres)
        if miss:
            report.update({"ok": False, "class": "b",
                           "problems": [f"build presence missing: {miss}"]})
            return False, report
        built = snap()
        seeded = []
        for a in pres["artifacts"]:
            if a.get("own") and a.get("state_class") == "archive_only" \
                    and a["kind"] in ("file", "log"):

                p = Path(resolve(a["path"]))
                if p.is_file():
                    with open(p, "a", encoding="utf-8") as fh:
                        fh.write("BT-CYCLE-SEED\n")
                    seeded.append(a["id"])
        report["seeded_archive_only"] = seeded
        v1 = battery_vector(sb_tool, env)
        report["battery_initial"] = {"rc": v1["rc"], "cases": len(v1["vector"]),
                                     "fails": [c for c, s in v1["vector"]
                                               if s == "FAIL"]}
        td = do_teardown(sb_tool)
        report["teardown"] = td
        remnants = owned_absent(sb_tool, pres)
        if remnants:
            report.update({"ok": False, "class": "a",
                           "problems": [f"remnants: {remnants}"]})
            return False, report
        post = snap()
        allowed_new = set()
        for a in pres["artifacts"]:
            if a.get("teardown") == "archive" and a.get("archive_to"):
                ap = Path(resolve(a["archive_to"]))
                try:
                    allowed_new.add(str(ap.relative_to(sandbox)))
                except ValueError:
                    pass
        tool_rel = str(sb_tool.relative_to(sandbox))
        unexpected = []
        for rel, sig in post.items():
            if "__pycache__" in Path(rel).parts:
                continue
            if rel not in pre and rel not in built and \
                    not any(rel == a or rel.startswith(a + "/")
                            for a in allowed_new) and \
                    not rel.startswith(tool_rel + "/"):
                unexpected.append(rel)
            if rel in pre and pre[rel] != sig and \
                    not rel.startswith(tool_rel + "/"):
                unexpected.append(rel + " (modified)")
        report["post_teardown_unexpected"] = unexpected
        if unexpected:
            report.update({"ok": False, "class": "a",
                           "problems": [f"undeclared residue: {unexpected}"]})
            return False, report
        for a in pres["artifacts"]:
            if a["id"] in seeded:
                ap = Path(resolve(a["archive_to"]))
                if not (ap.is_file() and "BT-CYCLE-SEED" in
                        ap.read_text(encoding="utf-8", errors="replace")):
                    report.update({"ok": False, "class": "c",
                                   "problems": [f"archive round-trip lost "
                                                f"seed for {a['id']}"]})
                    return False, report
        if not sb_tool.exists():
            shutil.copytree(tool_dir, sb_tool,
                            ignore=shutil.ignore_patterns("__pycache__"))
        rb2 = do_rebuild(sb_tool, payload_src=tool_dir)
        report["rebuild"] = rb2
        miss = owned_present(sb_tool, pres)
        if miss:
            report.update({"ok": False, "class": "b",
                           "problems": [f"rebuild presence missing: {miss}"]})
            return False, report
        v2 = battery_vector(sb_tool, env)
        report["battery_rebuilt"] = {"rc": v2["rc"], "cases": len(v2["vector"]),
                                     "fails": [c for c, s in v2["vector"]
                                               if s == "FAIL"]}
        if v1["rc"] != v2["rc"] or v1["vector"] != v2["vector"]:
            report.update({"ok": False, "class": "d",
                           "problems": ["battery outcome vectors differ",
                                        f"initial={v1['vector']}",
                                        f"rebuilt={v2['vector']}"]})
            return False, report
        if v2["rc"] != 0 or report["battery_rebuilt"]["fails"]:
            report.update({"ok": False, "class": "c",
                           "problems": ["rebuilt battery not green"]})
            return False, report
        report.update({"ok": True, "class": None,
                       "finished": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                 time.gmtime())})
        return True, report
    finally:
        for k in ("BT_ROOT", "BT_CRON_BODY"):
            os.environ.pop(k, None)
        shutil.rmtree(sandbox, ignore_errors=True)


# ---------------------------------------------------------------- inventory

def regenerate_inventory():
    """The presence manifests are the source; the DR inventory's
    generated entries are a projection of them (one source, no double
    bookkeeping). Entries not generated by this tool are preserved."""
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
    kept = [e for e in inv.get("entries", [])
            if e.get("updated_by") != "born-terminable (bt.py inventory)"]
    generated = []
    manifests = []
    for tool_dir in sorted(TS.iterdir()):
        pres, problems = load_presence(tool_dir)
        if pres is None:
            continue
        manifests.append(f"toolshop/{tool_dir.name}/presence.json")
        for a in pres["artifacts"]:
            generated.append({
                "inventory_id": None,
                "class": pres["inventory_classes"][0]
                if pres["inventory_classes"] else "FleetToolPhoneHooks",
                "what": f"{pres['tool']}: {a.get('note') or a['id']}",
                "locations": [a["path"]],
                "kill_effect": {"remove": "removed", "archive": "removed",
                                "sever": "severed",
                                "leave-inert": "left-but-inert"}[a["teardown"]],
                "dependencies": a.get("depends_on", []),
                "effect_spec": f"post-kill: artifact '{a['id']}' of "
                               f"{pres['tool']} is {a['teardown']}",
                "currency_triggers": ["promotion of " + pres["tool"],
                                      "presence.json change"],
                "last_updated": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                              time.gmtime()),
                "updated_by": "born-terminable (bt.py inventory)",
                "last_known_good_signature": presence_hash(tool_dir),
                "tolerated_variance": "none for owned artifacts",
                "risk_notes": "generated projection of "
                              f"toolshop/{tool_dir.name}/presence.json "
                              f"artifact {a['id']}; the manifest is the "
                              "source of truth",
            })
    generated.sort(key=lambda e: (e["what"], e["locations"]))
    n = len(kept)
    for i, e in enumerate(generated, start=1):
        e["inventory_id"] = f"PRESENCE-{n + i:04d}"
    inv["entries"] = kept + generated
    inv["manifest_projection"] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "generator": "toolshop/born-terminable/bt.py inventory",
        "manifests": manifests,
        "note": "entries[] rows with updated_by='born-terminable "
                "(bt.py inventory)' are a generated projection of the "
                "listed presence manifests; the manifests are the "
                "single source of truth",
    }
    tmp = INVENTORY.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(inv, indent=1), encoding="utf-8")
    os.replace(tmp, INVENTORY)
    return {"manifests": manifests, "generated_entries": len(generated),
            "preserved_entries": len(kept)}


# ---------------------------------------------------------------- main

def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "inventory":
        print(json.dumps(regenerate_inventory(), indent=1))
        return 0
    if len(argv) < 3:
        print("usage: bt.py <validate|teardown|rebuild|cycle> <tool_dir>")
        return 2
    tool_dir = argv[2]
    if cmd == "validate":
        name = None
        if "--name" in argv:
            name = argv[argv.index("--name") + 1]
        problems = validate(tool_dir, name)
        print(json.dumps({"tool": Path(tool_dir).name, "problems": problems,
                          "presence_hash": presence_hash(tool_dir)}, indent=1))
        return 1 if problems else 0
    if cmd == "teardown":
        r = do_teardown(tool_dir)
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    if cmd == "rebuild":
        r = do_rebuild(tool_dir)
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    if cmd == "cycle":
        name = None
        if "--name" in argv:
            name = argv[argv.index("--name") + 1]
        ok, report = cycle(tool_dir, name)
        print(json.dumps(report, indent=1))
        return 0 if ok else 1
    print(f"unknown command {cmd}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
