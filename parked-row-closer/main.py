import json
import re
import sys
from pathlib import Path


def stem_generation(job_id: str):
    match = re.match(r"^(.*)r(\d+)$", job_id)
    if match:
        return match.group(1), int(match.group(2))
    return job_id, 0


def eligible_successors(candidate_id: str, successor_ids):
    cand_stem, cand_gen = stem_generation(candidate_id)
    eligible = []
    for jid in successor_ids:
        if jid == candidate_id:
            continue
        stem, gen = stem_generation(jid)
        if stem == cand_stem and gen < cand_gen:
            continue
        eligible.append(jid)
    eligible.sort(key=lambda jid: (0 if stem_generation(jid)[0] == cand_stem else 1, -stem_generation(jid)[1], jid))
    return eligible


def find_root():
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / "REGISTRY.json").exists() and (current / "toolshop-backlog").is_dir():
            return current
        current = current.parent
    raise RuntimeError("Toolshop root not found")


def load_allowlist(path: Path):
    allow = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        allow.add(stripped)
    return allow


def is_production_tool(tool_name: str, registry: dict) -> bool:
    for branch_entries in registry.get("branches", {}).values():
        if isinstance(branch_entries, list):
            for item in branch_entries:
                if isinstance(item, dict) and item.get("id") == tool_name and item.get("status") == "production":
                    return True
    return False


def main() -> int:
    if len(sys.argv) == 1:
        print("NO ALLOW-LIST: closing nothing")
        return 0

    arg = sys.argv[1]
    if arg == "--self-test":
        root = find_root()
        print(f"ROOT={root.resolve()}")
        return 0

    allow_path = Path(arg)
    if not allow_path.exists():
        print(f"ERROR: allow-list file '{arg}' not found")
        return 1

    try:
        allow_set = load_allowlist(allow_path)
    except Exception as e:
        print(f"ERROR: cannot read allow-list: {e}")
        return 1

    if not allow_set:
        return 0

    root = find_root()
    registry_path = root / "REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))

    lib_path = root / "toolshop-backlog"
    sys.path.insert(0, str(lib_path))
    import toolshop_backlog

    jobs, _ = toolshop_backlog.load_jobs()

    promoted_successors = {}
    for jid, rec in jobs.items():
        if rec.get("status") == "promoted":
            tname = rec.get("tool_name")
            if tname:
                promoted_successors.setdefault(tname, []).append(jid)

    for job_id in sorted(allow_set):
        if job_id not in jobs:
            print(f"SKIP {job_id} unknown-job-id")
            continue
        record = jobs[job_id]
        if record.get("status") != "parked":
            print(f"SKIP {job_id} not-parked")
            continue
        tool_name = record.get("tool_name", "unknown")
        if not is_production_tool(tool_name, registry):
            print(f"SKIP {job_id} tool-not-production")
            continue
        if tool_name not in promoted_successors or not promoted_successors[tool_name]:
            print(f"SKIP {job_id} no-promoted-successor-same-tool")
            continue
        successors = eligible_successors(job_id, promoted_successors[tool_name])
        if not successors:
            print(f"SKIP {job_id} no-promoted-successor-same-tool")
            continue
        successor_job_id = successors[0]
        evidence = f"allow-list closure: REGISTRY promotion of {tool_name}; promoted successor {successor_job_id}"
        toolshop_backlog.append_job(record, "parked", "promoted", evidence)
        print(f"CLOSED {job_id} {tool_name} successor={successor_job_id}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
