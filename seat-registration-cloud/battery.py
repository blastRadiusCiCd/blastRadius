#!/usr/bin/env python3
"""Battery for seat-registration-cloud."""
import subprocess
import sys
import tempfile
import os
import main

def run(cmd, cwd):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr

def case_tool_invokable(tool_dir):
    code, output = run([sys.executable, "main.py"], tool_dir)
    if (code == 0 and 
        "@cf/meta/llama-3.2-3b-instruct" in output and 
        "overflow_short_check_only" in output and 
        "daily_neuron_cap=10000" in output and
        "VALIDATION ok" in output):
        print("CASE tool_invokable PASS must")
        return True
    print("CASE tool_invokable FAIL must")
    return False

def case_rows_carry_constraints(tool_dir):
    code, output = run([sys.executable, "main.py"], tool_dir)
    required = ["lane=overflow_short_check_only", "daily_neuron_cap=10000", 'budget_reset="00:00 UTC"', "primary_checker=false", "checker=no", "burst_fanout=false", "stop_when_budget_exhausted=true", "10000", "overflow_short_check_only"]
    if all(r in output for r in required):
        print("CASE rows_carry_constraints PASS must")
        return True
    print("CASE rows_carry_constraints FAIL must")
    return False

def case_neuron_cap_encoded(tool_dir):
    code, output = run([sys.executable, "main.py"], tool_dir)
    if "daily_neuron_cap=10000" in output and "overflow_short_check_only" in output and '"daily_neuron_cap":10000' in output and '"lane":"overflow_short_check_only"' in output:
        print("CASE neuron_cap_encoded PASS must")
        return True
    print("CASE neuron_cap_encoded FAIL must")
    return False

def case_no_credential_material(tool_dir):
    code, output = run([sys.executable, "main.py"], tool_dir)
    forbidden = ["Bearer ", "api_key", "token=", "sk-"]
    if not any(f in output for f in forbidden):
        print("CASE no_credential_material PASS must")
        return True
    print("CASE no_credential_material FAIL must")
    return False

def case_deprecated_model_absent(tool_dir):
    mutated = dict(main.RECORD)
    mutated["default_model"] = "@cf/meta/llama-3.2-1b-instruct"
    problems = main.validate(mutated)
    normal_rows = ' '.join(main.render_rows(main.RECORD))
    if len(problems) > 0 and "@cf/meta/llama-3.2-1b-instruct" not in normal_rows:
        print("CASE deprecated_model_absent PASS must")
        return True
    print("CASE deprecated_model_absent FAIL must")
    return False

def case_apply_idempotent(tool_dir):
    with tempfile.TemporaryDirectory() as tmp:
        index = os.path.join(tmp, "fixture.index")
        with open(index, 'w') as f:
            f.write("RTBL:00000001 | other.table | other | data\n")
        code1, out1 = run([sys.executable, "main.py", "--apply", "--index", index], tool_dir)
        if code1 != 0:
            print("CASE apply_idempotent FAIL must")
            return False
        with open(index, 'r') as f:
            after_first = f.read()
        if "cloud" not in after_first or "10000" not in after_first:
            print("CASE apply_idempotent FAIL must")
            return False
        code2, out2 = run([sys.executable, "main.py", "--apply", "--index", index], tool_dir)
        with open(index, 'r') as f:
            after_second = f.read()
        if code2 == 0 and after_first == after_second:
            print("CASE apply_idempotent PASS must")
            return True
        print("CASE apply_idempotent FAIL must")
        return False

def case_conflict_refused_helpers_only(tool_dir):
    with tempfile.TemporaryDirectory() as tmp:
        index = os.path.join(tmp, "fixture.index")
        conflicting = 'RTBL:00000050 | fleet-dispatcher.helpers | cloud | ~/dummy.py | @cf/meta/llama-3.2-3b-instruct | env=OTHER | 1 | RTG:L00 | OLD | 2026-01-01T00:00:00Z'
        original_content = conflicting + '\n'
        with open(index, 'w') as f:
            f.write(original_content)
        code, out = run([sys.executable, "main.py", "--apply", "--index", index], tool_dir)
        with open(index, 'r') as f:
            final_content = f.read()
        if code == 3 and final_content == original_content and "conflict refused" in out:
            print("CASE conflict_refused_helpers_only PASS must")
            return True
        print("CASE conflict_refused_helpers_only FAIL must")
        return False

def case_conflict_refused_burst_only(tool_dir):
    with tempfile.TemporaryDirectory() as tmp:
        index = os.path.join(tmp, "fixture.index")
        conflicting = 'RTBL:00000051 | seat-burst.seats | cloud | command | ["api","POST","/accounts/{account}/ai/run/{model}"] | {"invocation":"api","path":"/accounts/{account}/ai/run/{model}","timeout":900,"attach_residue":false,"daily_neuron_cap":9999} | 1 | RTG:L00 | OLD | 2026-01-01T00:00:00Z'
        original_content = conflicting + '\n'
        with open(index, 'w') as f:
            f.write(original_content)
        code, out = run([sys.executable, "main.py", "--apply", "--index", index], tool_dir)
        with open(index, 'r') as f:
            final_content = f.read()
        if code == 3 and final_content == original_content and "conflict refused" in out:
            print("CASE conflict_refused_burst_only PASS must")
            return True
        print("CASE conflict_refused_burst_only FAIL must")
        return False

if __name__ == "__main__":
    tool_dir = os.path.dirname(os.path.abspath(__file__))
    cases = [
        case_tool_invokable,
        case_rows_carry_constraints,
        case_neuron_cap_encoded,
        case_no_credential_material,
        case_deprecated_model_absent,
        case_apply_idempotent,
        case_conflict_refused_helpers_only,
        case_conflict_refused_burst_only
    ]
    all_pass = True
    for case_func in cases:
        if not case_func(tool_dir):
            all_pass = False
    sys.exit(0 if all_pass else 1)
