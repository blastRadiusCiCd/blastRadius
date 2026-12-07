#!/usr/bin/env python3
"""Born-terminable implementation (stdlib only). Thin logic driven by presence.json."""
import json
import sys
from pathlib import Path


def _get_workspace():
    path = Path(__file__).resolve()
    for _ in range(30):
        if (path / "toolshop").is_dir() and (path / "indexes").is_dir():
            return path
        parent = path.parent
        if parent == path:
            break
        path = parent
    raise RuntimeError("workspace root not found via ascent")


def resolve_path(pstr):
    ws = _get_workspace()
    pstr = pstr.replace("{workspace}", str(ws))
    pstr = pstr.replace("{toolshop}", str(ws / "toolshop"))
    pstr = pstr.replace("{home}", str(ws.parent))
    return Path(pstr)


def teardown():
    presence = json.loads((Path(__file__).parent / "presence.json").read_text())
    for art in presence.get("artifacts", []):
        if art.get("teardown") in ("remove", "sever") and art.get("own", False):
            path = resolve_path(art.get("path", ""))
            if path.exists():
                try:
                    if path.is_file():
                        path.unlink()
                    elif path.is_dir():
                        print("Teardown would rm dir:", path)
                except Exception:
                    pass
    print("teardown completed")


def rebuild():
    presence = json.loads((Path(__file__).parent / "presence.json").read_text())
    for art in presence.get("artifacts", []):
        if art.get("rebuild", {}).get("method") == "re-register":
            line = art.get("rebuild", {}).get("line", "")
            if line:
                path = resolve_path(art.get("path", ""))
                if path.exists():
                    content = path.read_text(encoding="utf-8")
                    if line not in content:
                        with open(path, "a", encoding="utf-8") as f:
                            f.write("\n" + line + "\n")
                print(f"Re-registered {art.get('id')}")
    print("rebuild completed (payload method)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "teardown":
        teardown()
    elif cmd == "rebuild":
        rebuild()
    else:
        print("unknown bt command")
        sys.exit(1)
