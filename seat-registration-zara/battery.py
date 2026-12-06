import subprocess
import tempfile
import os
import shutil
import json
import sys
from main import RECORD, validate, render_rows

CASES = [
    "tool_invokable",
    "rows_carry_constraints",
    "apply_idempotent",
    "conflict_refused",
    "no_credential_material",
    "serial_group_encoded",
    "free_models_only"
]

def run(args, cwd, index_path=None):
    cmd = ["python3", "main.py"] + args
    env = os.environ.copy()
    if index_path:
        env["INDEX"] = index_path
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    return result.returncode, result.stdout, result.stderr

def case_tool_invokable(tmp):
    code, out, err = run([], tmp)
    if code != 0:
        print("CASE tool_invokable FAIL must")
        return False
    h, b = render_rows(RECORD)
    if h not in out or b not in out or "VALIDATION ok" not in out:
        print("CASE tool_invokable FAIL must")
        return False
    print("CASE tool_invokable PASS must")
    return True

def case_rows_carry_constraints(tmp):
    h, b = render_rows(RECORD)
    required = ["serial_only=true", "max_concurrent=1", "serial_group=zara",
                "on_429=stop_and_pause", "parallel=false", "free_models_only=true",
                "ZAI_HELPER", "glm-4.7-flash"]
    if not all(r in h or r in b for r in required):
        print("CASE rows_carry_constraints FAIL must")
        return False
    print("CASE rows_carry_constraints PASS must")
    return True

def case_apply_idempotent(tmp):
    idx = os.path.join(tmp, "index.txt")
    with open(idx, "w") as f:
        f.write("RTBL:0001 | other.table | other | ...\n")
    code1, _, _ = run(["--apply", "--index", idx], tmp)
    if code1 != 0:
        print("CASE apply_idempotent FAIL must")
        return False
    before = open(idx).read()
    code2, _, _ = run(["--apply", "--index", idx], tmp)
    after = open(idx).read()
    if code2 != 0 or before != after:
        print("CASE apply_idempotent FAIL must")
        return False
    print("CASE apply_idempotent PASS must")
    return True

def case_conflict_refused(tmp):
    idx = os.path.join(tmp, "index.txt")
    conflicting_helpers = (
        "RTBL:999 | fleet-dispatcher.helpers | zara | "
        "~/old/path | old-model | env=OLD | 1 | RTG:L00 | "
        "OLD-NOTE | 2026-01-01T00:00:00Z\n"
    )
    with open(idx, "w") as f:
        f.write(conflicting_helpers)
    code, out, err = run(["--apply", "--index", idx], tmp)
    after = open(idx).read()
    if code != 3 or after != conflicting_helpers:
        print("CASE conflict_refused FAIL must")
        return False
    print("CASE conflict_refused PASS must")
    return True

def case_no_credential_material(tmp):
    h, b = render_rows(RECORD)
    if any(p in (h+b).lower() for p in ("bearer", "api_key", "token=", "sk-")):
        print("CASE no_credential_material FAIL must")
        return False
    print("CASE no_credential_material PASS must")
    return True

def case_serial_group_encoded(tmp):
    h, b = render_rows(RECORD)
    if "serial_only=true" not in h:
        print("CASE serial_group_encoded FAIL must")
        return False
    fields = [f.strip() for f in b.split("|")]
    config_str = fields[5]
    config = json.loads(config_str)
    if config.get("serial_group") != "zara" or config.get("max_concurrent") != 1:
        print("CASE serial_group_encoded FAIL must")
        return False
    print("CASE serial_group_encoded PASS must")
    return True

def case_free_models_only(tmp):
    h, b = render_rows(RECORD)
    models_in_output = {"glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash"}
    if not all(m in (h+b) for m in models_in_output):
        print("CASE free_models_only FAIL must")
        return False
    if any(m not in models_in_output for m in ("gpt", "claude", "sonnet", "grok")) and any(m in (h+b) for m in ("gpt", "claude", "sonnet", "grok")):
        print("CASE free_models_only FAIL must")
        return False
    print("CASE free_models_only PASS must")
    return True


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        with open("main.py", "w") as f:
            f.write(open(os.path.join(os.path.dirname(__file__), "main.py")).read())
        success = True
        success &= case_tool_invokable(tmp)
        success &= case_rows_carry_constraints(tmp)
        success &= case_apply_idempotent(tmp)
        success &= case_conflict_refused(tmp)
        success &= case_no_credential_material(tmp)
        success &= case_serial_group_encoded(tmp)
        success &= case_free_models_only(tmp)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
