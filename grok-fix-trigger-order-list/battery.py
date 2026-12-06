
#!/usr/bin/env python3
"""Battery for trigger order list fix.

Drives REAL patched watcher via main.py subprocess in hermetic
tempfile.mkdtemp sandboxes with sandboxed HOME. Never imports watcher.
Exactly one CASE line per case. Exits 0 only if every must passes.
Fails against production (sorted-only) on order-honored-non-alpha."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def write_table(path, tool_names, order=None, command=None, trigger_path=None):
    tools = {}
    for name in tool_names:
        tools[name] = {
            "command": command or [sys.executable, "-c", "print('CHANGE: ok')"],
            "enabled": True,
            "judgment_on_change": "battery fixture",
            "timeout_seconds": 60,
            "triggers": [{
                "id": "always",
                "type": "state_age",
                "path": str(trigger_path) if trigger_path else "/tmp/marker",
                "max_age_hours": 0.0001
            }]
        }
    table = {
        "comment": "Battery fixture",
        "tools": tools,
        "version": 1
    }
    if order is not None:
        table["order"] = order
    path.write_text(json.dumps(table, indent=2))
    return table


def set_old_mtime(p):
    old = time.time() - 36000
    os.utime(p, (old, old))


def get_fire_order(stdout_bytes, log_path):
    stdout_order = []
    for line in stdout_bytes.decode("utf-8", errors="replace").splitlines():
        if line.startswith("CHANGE: trigger fired "):
            name = line.split("fired ", 1)[1].split(None, 1)[0]
            stdout_order.append(name)
    log_order = []
    if log_path.exists():
        for line in log_path.read_text().splitlines():
            try:
                rec = json.loads(line)
                if rec.get("event") == "fire":
                    log_order.append(rec.get("tool_name"))
            except Exception:
                pass
    return stdout_order, log_order


def run_main(table_path, state_dir, extra_env=None):
    here = Path(__file__).parent
    main_py = here / "main.py"
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(main_py), "run", "--table", str(table_path),
         "--state-dir", str(state_dir)],
        env=env, capture_output=True, timeout=30)


def case_order_honored_non_alpha():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "marker.json"
        marker.write_text("{}")
        set_old_mtime(marker)
        tool_names = ["zeta", "alpha", "mid"]
        order = ["zeta", "mid", "alpha"]
        write_table(table_p, tool_names, order, trigger_path=marker)
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        r = run_main(table_p, state, env)
        so, lo = get_fire_order(r.stdout, state / "trigger-watcher.log.jsonl")
        if (so == ["zeta", "mid", "alpha"] and
            lo == ["zeta", "mid", "alpha"] and r.returncode == 0):
            print("CASE order-honored-non-alpha PASS must")
            return True
        print("CASE order-honored-non-alpha FAIL must")
        return False


def case_pipeline_abcd_preserved():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "marker.json"
        marker.write_text("{}")
        set_old_mtime(marker)
        tool_names = ["pipeline-d-sweep", "pipeline-b-feeder",
                      "pipeline-a-consumer", "pipeline-c-consumer"]
        order = ["pipeline-a-consumer", "pipeline-b-feeder",
                 "pipeline-c-consumer", "pipeline-d-sweep"]
        write_table(table_p, tool_names, order, trigger_path=marker)
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        r = run_main(table_p, state, env)
        so, lo = get_fire_order(r.stdout, state / "trigger-watcher.log.jsonl")
        expected = ["pipeline-a-consumer", "pipeline-b-feeder",
                    "pipeline-c-consumer", "pipeline-d-sweep"]
        if (so == expected and lo == expected and r.returncode == 0):
            print("CASE pipeline-abcd-preserved PASS must")
            return True
        print("CASE pipeline-abcd-preserved FAIL must")
        return False


def case_no_order_fallback_sorted():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "marker.json"
        marker.write_text("{}")
        set_old_mtime(marker)
        tool_names = ["beta", "alpha"]
        write_table(table_p, tool_names, None, trigger_path=marker)
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        r = run_main(table_p, state, env)
        so, lo = get_fire_order(r.stdout, state / "trigger-watcher.log.jsonl")
        if (so == ["alpha", "beta"] and lo == ["alpha", "beta"] and
            r.returncode == 0):
            print("CASE no-order-fallback-sorted PASS must")
            return True
        print("CASE no-order-fallback-sorted FAIL must")
        return False


def case_partial_order_unlisted_sorted_after():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "marker.json"
        marker.write_text("{}")
        set_old_mtime(marker)
        tool_names = ["zeta", "alpha", "mid"]
        order = ["mid"]
        write_table(table_p, tool_names, order, trigger_path=marker)
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        r = run_main(table_p, state, env)
        so, lo = get_fire_order(r.stdout, state / "trigger-watcher.log.jsonl")
        if (so == ["mid", "alpha", "zeta"] and
            lo == ["mid", "alpha", "zeta"] and r.returncode == 0):
            print("CASE partial-order-unlisted-sorted-after PASS must")
            return True
        print("CASE partial-order-unlisted-sorted-after FAIL must")
        return False


def case_unknown_duplicate_order_tolerated():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "marker.json"
        marker.write_text("{}")
        set_old_mtime(marker)
        tool_names = ["alpha", "mid", "zeta"]
        order = ["ghost-tool", "mid", "mid", "alpha"]
        write_table(table_p, tool_names, order, trigger_path=marker)
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        r = run_main(table_p, state, env)
        so, lo = get_fire_order(r.stdout, state / "trigger-watcher.log.jsonl")
        if (r.returncode == 0 and so == ["mid", "alpha", "zeta"] and
            lo == ["mid", "alpha", "zeta"]):
            print("CASE unknown-duplicate-order-tolerated PASS must")
            return True
        print("CASE unknown-duplicate-order-tolerated FAIL must")
        return False


def case_production_table_order_valid():
    table_p = Path(__file__).parent / "triggers.json"
    try:
        table = json.loads(table_p.read_text())
        order = table.get("order")
        tools = list(table["tools"].keys())
        if (isinstance(order, list) and
            len(order) == len(tools) and
            len(set(order)) == len(tools) and
            all(n in tools for n in order) and
            order.index("pipeline-a-consumer") <
            order.index("pipeline-b-feeder") <
            order.index("pipeline-c-consumer") <
            order.index("pipeline-d-sweep")):
            print("CASE production-table-order-valid PASS must")
            return True
    except Exception:
        pass
    print("CASE production-table-order-valid FAIL must")
    return False


def case_backoff_preserved():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        state = tmp / "state"
        state.mkdir()
        table_p = tmp / "triggers.json"
        marker = state / "hung.marker"
        marker.write_text("")
        set_old_mtime(marker)
        code = (
            "import sys,time\nprint('CHANGE: ok')\n"
            f"with open('{marker}', 'a') as f: f.write('line\\n')\n"
            "time.sleep(30)"
        )
        tool_names = ["hung-tool"]
        table = write_table(table_p, tool_names, None, command=[sys.executable, "-c", code], trigger_path=marker)
        table["tools"]["hung-tool"]["timeout_seconds"] = 1
        table["tools"]["hung-tool"]["backoff_seconds"] = 30
        table_p.write_text(json.dumps(table, indent=2))
        env = {"HOME": str(tmp / "home")}
        (tmp / "home").mkdir()
        # pass 1 - expect timeout
        r1 = run_main(table_p, state, env)
        logp = state / "trigger-watcher.log.jsonl"
        lines1 = marker.read_text().count("line")
        if lines1 != 1:
            print("CASE backoff-preserved FAIL must")
            return False
        # pass 2 - must be fast and hit backoff skip
        t0 = time.time()
        r2 = run_main(table_p, state, env)
        elapsed = time.time() - t0
        lines2 = marker.read_text().count("line")
        has_skip = False
        if logp.exists():
            for line in logp.read_text().splitlines():
                try:
                    if '"skip_backoff"' in line and '"hung-tool"' in line:
                        has_skip = True
                except Exception:
                    pass
        if (lines2 == 1 and elapsed < 5 and has_skip and r2.returncode == 0):
            print("CASE backoff-preserved PASS must")
            return True
        print("CASE backoff-preserved FAIL must")
        return False


def main():
    cases = [
        case_order_honored_non_alpha,
        case_pipeline_abcd_preserved,
        case_no_order_fallback_sorted,
        case_partial_order_unlisted_sorted_after,
        case_unknown_duplicate_order_tolerated,
        case_production_table_order_valid,
        case_backoff_preserved,
    ]
    results = [c() for c in cases]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
