#!/usr/bin/env python3
"""Ensures every tool in the trigger table carries an explicit timeout_seconds
in the justified range (10..900). Idempotent when values are already correct.
"""
import json
import sys
from pathlib import Path


def justified_timeout(name: str) -> int:
    """Keyword-based justification. Any name containing consumer/feeder/
    pipeline/sweep receives 450; all others receive 180. Real-table values
    that are already in range are left unchanged.
    """
    lower = name.lower()
    if any(k in lower for k in ("consumer", "feeder", "pipeline", "sweep")):
        return 450
    return 180


def discover_triggers() -> Path:
    """HOME-independent, sandbox-proof discovery.

    Ascends from BOTH __file__ and cwd. At every ancestor checks the exact
    joined-parts candidates required by the charter:
    workspace/toolshop/trigger-substrate/triggers.json,
    toolshop/trigger-substrate/triggers.json and
    trigger-substrate/triggers.json. Never relies on Path.home() or any
    literal absolute path.
    """
    bases = [Path(__file__).resolve().parent, Path.cwd()]
    candidates = [
        Path("workspace/toolshop/trigger-substrate/triggers.json"),
        Path("toolshop/trigger-substrate/triggers.json"),
        Path("trigger-substrate/triggers.json"),
    ]
    visited = set()
    for base in bases:
        current = base
        for _ in range(30):
            curr_str = str(current.resolve())
            if curr_str in visited:
                break
            visited.add(curr_str)
            for cand in candidates:
                candidate = current / cand
                if candidate.is_file():
                    return candidate.resolve()
            if current.parent == current:
                break
            current = current.parent
    raise RuntimeError("real triggers.json not found by discovery.")


def normalize_table(path: Path) -> bool:
    """Return True if the file was changed."""
    original = path.read_text(encoding="utf-8")
    data = json.loads(original)
    tools_section = data.get("tools")
    if tools_section is None:
        print("WARNING: no tools key", file=sys.stderr)
        print("UNCHANGED")
        return False

    changed = False

    if isinstance(tools_section, dict):
        for name, cfg in tools_section.items():
            if not isinstance(cfg, dict):
                continue
            timeout = cfg.get("timeout_seconds")
            if not isinstance(timeout, int) or timeout < 10 or timeout > 900:
                cfg["timeout_seconds"] = justified_timeout(name)
                changed = True
    elif isinstance(tools_section, list):
        for entry in tools_section:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name", "unnamed")
            timeout = entry.get("timeout_seconds")
            if not isinstance(timeout, int) or timeout < 10 or timeout > 900:
                entry["timeout_seconds"] = justified_timeout(name)
                changed = True
    else:
        print("WARNING: tools is neither dict nor list", file=sys.stderr)
        print("UNCHANGED")
        return False

    if changed:
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("CHANGED")
        return True
    print("UNCHANGED")
    return False


def main() -> None:
    triggers_path = discover_triggers()
    normalize_table(triggers_path)


if __name__ == "__main__":
    main()
