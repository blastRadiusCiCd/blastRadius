import importlib.util
import json
import sys
from pathlib import Path

def _find_root():
    p = Path(__file__).resolve().parent
    while p != p.parent:
        if (p / "REGISTRY.json").exists() and (p / "born-terminable" / "bt.py").exists():
            return p
        p = p.parent
    return None

_cycle_func = None
_load_error = None

def guarded_cycle(tool_dir, name=None):
    global _cycle_func, _load_error
    if _load_error is None and _cycle_func is None:
        root = _find_root()
        if root is None:
            _load_error = "root resolution failed"
        else:
            try:
                engine_path = root / "born-terminable" / "bt.py"
                spec = importlib.util.spec_from_file_location("bt_engine", str(engine_path))
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                _cycle_func = getattr(module, "cycle", None)
                if _cycle_func is None:
                    _load_error = "bt.py has no 'cycle' function"
            except Exception as e:
                _load_error = f"{type(e).__name__}: {e}"
    tool_name = name or Path(tool_dir).name
    if _load_error is not None:
        return False, {
            "tool": tool_name,
            "ok": False,
            "class": "s",
            "problems": [f"cycle engine load failure: {_load_error}"]
        }
    try:
        return _cycle_func(tool_dir, name)
    except Exception as e:
        return False, {
            "tool": tool_name,
            "ok": False,
            "class": "s",
            "problems": [f"cycle engine exception: {type(e).__name__}: {str(e)}"]
        }

def main(argv=None):
    if argv is None:
        argv = sys.argv
    try:
        if len(argv) < 2:
            tool_dir = "."
        else:
            tool_dir = argv[1]
        name = None
        if "--name" in argv:
            try:
                idx = argv.index("--name")
                if idx + 1 < len(argv):
                    name = argv[idx + 1]
            except IndexError:
                name = None
        ok, report = guarded_cycle(tool_dir, name)
        print(json.dumps(report, indent=1))
        return 0 if ok else 1
    except Exception as e:
        report = {
            "ok": False,
            "class": "s",
            "problems": [f"bt_guard main exception: {type(e).__name__}: {str(e)}"]
        }
        print(json.dumps(report, indent=1))
        return 1

if __name__ == "__main__":
    sys.exit(main())
