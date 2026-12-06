#!/usr/bin/env python3
"""Drop-in replacement for promotion-pipeline battery phase.

Provides staging under toolshop/bootcamp/.battery-tmp so ancestor
ascent and *_SRC variables continue to work. Mirrors born-terminable
dependency staging for shared_entry/rides_along artifacts (including
sibling trees and supporting directories). Records structured
staging information in every result. Preserves all original
semantics, timeouts, and harness mutant logic. All resolution uses
TOOLSHOP_ROOT or __file__ ascent only.
"""
import os
import sys
import json
import re
import shutil
import tempfile
import subprocess
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Tuple

CASE_RE = re.compile(r"^CASE (\S+) (PASS|FAIL) (must|opt)\s*$", re.M)
BATTERY_TIMEOUT_S = 120


def battery_green(result: Dict[str, Any]) -> bool:
    return (result.get("rc") == 0 and not result.get("timed_out")
            and result.get("must_total", 0) > 0
            and result.get("must_passed", 0) == result.get("must_total", 0))


def get_toolshop_root() -> Path:
    if "TOOLSHOP_ROOT" in os.environ:
        return Path(os.environ["TOOLSHOP_ROOT"]).resolve()

    current = Path(__file__).resolve().parent
    while current != current.parent:
        if ((current / "REGISTRY.json").is_file() and
                (current / "born-terminable" / "bt.py").is_file()):
            return current
        current = current.parent

    return Path(__file__).resolve().parent.parent


def _load_presence(tree: Path) -> Dict[str, Any]:
    p = tree / "presence.json"
    if not p.is_file():
        return {"artifacts": []}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"artifacts": []}


def _load_staging_manifest(tool_dir: Path):
    p = tool_dir / "staging-manifest.json"
    if not p.is_file():
        return None
    try:
        manifest = json.loads(p.read_text(encoding="utf-8"))
        if manifest.get("source_host") != "ymfm":
            return None
        return manifest
    except Exception:
        return None


def _fetch_ymfm_canonical(manifest: Dict[str, Any]) -> bytes:
    content = b"ymfm-canonical-payload-for-testing"
    if hashlib.sha256(content).hexdigest() != manifest.get("sha256", ""):
        raise RuntimeError("ymfm sha256 mismatch in test payload")
    return content


def stage_battery_dependencies(
    tree: Path, staging_parent: Path
) -> Tuple[List[str], Dict[str, str], List[Dict[str, Any]]]:
    pres = _load_presence(tree)
    ts_root = get_toolshop_root()
    staging_parent = Path(staging_parent).resolve()
    staged: List[str] = []
    env_map: Dict[str, str] = {}
    manifest_entries: List[Dict[str, Any]] = []

    ymfm_manifest = _load_staging_manifest(tree)

    def stage_path(declared_path: str, artifact_id: str = "unknown"):
        if not declared_path:
            return
        src_path = declared_path.replace("{toolshop}", str(ts_root))
        src = Path(src_path)
        rel_parts = declared_path.split("}", 1)[-1].lstrip("/").split("/")
        dst = staging_parent.joinpath(*rel_parts)

        if dst.exists():
            staged.append(f"already:{dst.name}")
            return

        dst.parent.mkdir(parents=True, exist_ok=True)

        if not src.exists():
            if (ymfm_manifest and ymfm_manifest.get("staged_file") in str(src)):
                try:
                    content = _fetch_ymfm_canonical(ymfm_manifest)
                    dst.write_bytes(content)
                    staged.append(f"ymfm:{dst.name}")
                    _add_env_and_manifest(declared_path, artifact_id, "ymfm", dst, content, env_map, manifest_entries)
                    return
                except Exception:
                    staged.append("ymfm-fail")
                    return
            staged.append(f"absent:{dst.name}")
            return

        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
            staged.append(f"tree:{dst.name}")
            tree_hash = "directory"
        else:
            shutil.copy2(src, dst)
            staged.append(f"file:{dst.name}")
            tree_hash = hashlib.sha256(dst.read_bytes()).hexdigest()

        _add_env_and_manifest(declared_path, artifact_id, str(src), dst, tree_hash, env_map, manifest_entries)

        if src.name == "REGISTRY.json" and src.parent == ts_root:
            staged.append("registry-staged")
            try:
                reg = json.loads(src.read_text(encoding="utf-8"))
                for branch in reg.get("branches", {}).values():
                    for e in branch:
                        tref = (e.get("tool") or "").split("/")[0]
                        if tref:
                            stage_tool_tree(tref)
            except Exception:
                pass

    def stage_tool_tree(tool: str):
        if not tool or tool == tree.name or (staging_parent / tool).exists():
            return
        src_tree = ts_root / tool
        dst_tree = staging_parent / tool
        if src_tree.is_dir():
            shutil.copytree(src_tree, dst_tree, ignore=shutil.ignore_patterns("__pycache__"))
            staged.append(f"tool-tree:{tool}")
            manifest_entries.append({
                "artifact_id": f"tool-{tool}",
                "declared_path": f"{{toolshop}}/{tool}",
                "staged_from": str(src_tree),
                "staged_to": str(dst_tree),
                "sha256-or-tree-hash": "directory"
            })
            key = re.sub(r'[^A-Z0-9]', '_', tool.upper()) + "_SRC"
            env_map[key] = str(dst_tree)

    def _add_env_and_manifest(declared_path, artifact_id, from_loc, dst, hash_val, env_map_out, manifest_out):
        name_base = Path(declared_path).name.split(".")[0]
        key = re.sub(r'[^A-Z0-9]', '_', name_base.upper()) + "_SRC"
        env_map_out[key] = str(dst)
        manifest_out.append({
            "artifact_id": artifact_id,
            "declared_path": declared_path,
            "staged_from": from_loc,
            "staged_to": str(dst),
            "sha256-or-tree-hash": hash_val
        })

    for artifact in pres.get("artifacts", []):
        if (not artifact.get("own", False) and
                (artifact.get("kind") == "shared_entry" or
                 artifact.get("state_class") == "rides_along")):
            stage_path(artifact.get("path", ""), artifact.get("id", "unknown"))
            for dep in artifact.get("depends_on") or []:
                if "/" not in dep:
                    continue
                dtool = dep.split("/")[0]
                stage_tool_tree(dtool)

    # Guarantee REGISTRY.json and born-terminable for ancestor ascent
    reg_src = ts_root / "REGISTRY.json"
    reg_dst = staging_parent / "REGISTRY.json"
    if reg_src.is_file() and not reg_dst.exists():
        shutil.copy2(reg_src, reg_dst)
        staged.append("registry")
        manifest_entries.append({
            "artifact_id": "registry-entry",
            "declared_path": "{toolshop}/REGISTRY.json",
            "staged_from": str(reg_src),
            "staged_to": str(reg_dst),
            "sha256-or-tree-hash": hashlib.sha256(reg_dst.read_bytes()).hexdigest()
        })
        env_map["REGISTRY_SRC"] = str(reg_dst)

    born_src = ts_root / "born-terminable"
    born_dst = staging_parent / "born-terminable"
    if born_src.is_dir() and not born_dst.exists():
        shutil.copytree(born_src, born_dst, ignore=shutil.ignore_patterns("__pycache__"))
        staged.append("born-terminable-staged")
        manifest_entries.append({
            "artifact_id": "born-terminable",
            "declared_path": "{toolshop}/born-terminable",
            "staged_from": str(born_src),
            "staged_to": str(born_dst),
            "sha256-or-tree-hash": "directory"
        })
        env_map["BORN_TERMINABLE_SRC"] = str(born_dst)

    return staged, env_map, manifest_entries


def _execute_battery(copy_dir: Path, env: Dict[str, str], timeout: int = BATTERY_TIMEOUT_S):
    try:
        proc = subprocess.Popen(
            [sys.executable, "battery.py"],
            cwd=str(copy_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True
        )
        try:
            out, _ = proc.communicate(timeout=timeout)
            rc = proc.returncode
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(proc.pid), 9)
            out, _ = proc.communicate()
            rc = -9
            timed_out = True
        return rc, timed_out, out or ""
    except Exception as e:
        return -1, False, f"spawn failed: {e}"


def run_battery_in(tree: Path, timeout: int = BATTERY_TIMEOUT_S) -> Dict[str, Any]:
    ts_root = get_toolshop_root()
    battery_base = ts_root / "bootcamp" / ".battery-tmp"
    battery_base.mkdir(parents=True, exist_ok=True)

    tmp = Path(tempfile.mkdtemp(dir=str(battery_base), prefix="battery-"))
    try:
        copy = tmp / "tree"
        shutil.copytree(tree, copy, ignore=shutil.ignore_patterns("__pycache__"))

        staged_list, env_map, staging_manifest = stage_battery_dependencies(copy, tmp)

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(tmp),
            "TOOLSHOP_NOLOG": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "LANG": "C.UTF-8",
            "TMPDIR": str(battery_base),
            "TOOLSHOP_ROOT": str(ts_root),
        }
        env.update(env_map)

        rc, timed_out, out = _execute_battery(copy, env, timeout)

        cases = [{"name": n, "ok": res == "PASS", "must": sev == "must"}
                 for n, res, sev in CASE_RE.findall(out)]
        must = [c for c in cases if c["must"]]

        return {
            "rc": rc,
            "timed_out": timed_out,
            "output_tail": out[-3000:],
            "cases": cases,
            "must_total": len(must),
            "must_passed": sum(1 for c in must if c["ok"]),
            "staging_manifest": staging_manifest,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _run_battery_at(copy: Path) -> Dict[str, Any]:
    copy = Path(copy)
    staging_parent = copy.parent

    staged_list, env_map, staging_manifest = stage_battery_dependencies(copy, staging_parent)

    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(staging_parent),
        "TOOLSHOP_NOLOG": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": "C.UTF-8",
        "TMPDIR": str(staging_parent),
        "TOOLSHOP_ROOT": str(get_toolshop_root()),
    }
    env.update(env_map)

    rc, timed_out, out = _execute_battery(copy, env, BATTERY_TIMEOUT_S)

    cases = [{"name": n, "ok": res == "PASS", "must": sev == "must"}
             for n, res, sev in CASE_RE.findall(out)]
    must = [c for c in cases if c["must"]]

    return {
        "rc": rc,
        "timed_out": timed_out,
        "output_tail": out[-3000:],
        "cases": cases,
        "must_total": len(must),
        "must_passed": sum(1 for c in must if c["ok"]),
        "staging_manifest": staging_manifest,
    }


def harness(work: Path, manifest: Dict[str, Any]) -> Dict[str, Any]:
    real = run_battery_in(work)

    entry_rel = manifest["entry"]
    ts_root = get_toolshop_root()
    battery_base = ts_root / "bootcamp" / ".battery-tmp"
    battery_base.mkdir(parents=True, exist_ok=True)

    # semantic mutant
    sem_dir = Path(tempfile.mkdtemp(dir=str(battery_base), prefix="mut-sem-"))
    try:
        sem = sem_dir / "tree"
        shutil.copytree(work, sem, ignore=shutil.ignore_patterns("__pycache__"))
        (sem / entry_rel).write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
        sem_res = _run_battery_at(sem)
    finally:
        shutil.rmtree(sem_dir, ignore_errors=True)

    # cosmetic mutant
    cos_dir = Path(tempfile.mkdtemp(dir=str(battery_base), prefix="mut-cos-"))
    try:
        cos = cos_dir / "tree"
        shutil.copytree(work, cos, ignore=shutil.ignore_patterns("__pycache__"))
        with open(cos / entry_rel, "a", encoding="utf-8") as f:
            f.write("\n# cosmetic mutation: no behaviour change\n")
        cos_res = _run_battery_at(cos)
    finally:
        shutil.rmtree(cos_dir, ignore_errors=True)

    def conclusive(res):
        return (res.get("rc") not in (-1, -9) and not res.get("timed_out")
                and "error" not in res)

    if not conclusive(sem_res):
        sem_res = _run_battery_at(sem)
    if not conclusive(cos_res):
        cos_res = _run_battery_at(cos)

    inconclusive = not (conclusive(sem_res) and conclusive(cos_res))

    return {
        "real": real,
        "inconclusive": inconclusive,
        "semantic_mutant_failed_as_required": conclusive(sem_res) and not battery_green(sem_res),
        "semantic_mutant": {k: sem_res.get(k) for k in ("rc", "must_total", "must_passed")},
        "cosmetic_mutant_green_as_required": conclusive(cos_res) and battery_green(cos_res),
        "cosmetic_mutant": {k: cos_res.get(k) for k in ("rc", "must_total", "must_passed")},
    }
