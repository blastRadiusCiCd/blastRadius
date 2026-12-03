#!/usr/bin/env python3
"""Battery for break-classifier. Every case drives the tool's CLI
(--stdin) as a subprocess — behaviour, not internals. Protocol: one
CASE line per case, exit 0 only if every must-pass case passes."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, "classifier.py")

DOWN = {"rows": [{"daemon": "dispatcher", "unit": "dispatcher.service",
                  "alive": False, "unit_state": "activating"},
                 {"daemon": "journalist", "unit": "journalist.service",
                  "alive": True, "unit_state": "active"}]}
UP = {"rows": [{"daemon": "dispatcher", "unit": "dispatcher.service",
                "alive": True, "unit_state": "active"}]}

CASES = []


def case(name, manifest, journalist, want_cls, want_sub=None):
    CASES.append((name, manifest, journalist, want_cls, want_sub))


def M(**kw):
    base = {"episode_id": "BATTERY", "subject": {
        "daemon": "dispatcher", "unit": "dispatcher.service",
        "actor_id": "ACT:00000006", "component_id": "CMP:00000016"},
        "signals": [], "evidence": {}}
    base.update(kw)
    return base


case("permission-break-env-changed", M(
    signals=["error_pattern", "restart_churn"],
    evidence={
        "log_lines": ["PermissionError: [Errno 13] Permission denied: "
                      "'/home/blast-radius/workspace-corpus/x/y.jsonl'"],
        "unit_state": "activating",
        "fingerprint": {
            "promotion": {"component_hash": "c0ffee",
                          "dependencies": {}, "modes": {"tree": "2755"},
                          "format_versions": {}},
            "live": {"component_hash": "c0ffee",
                     "dependencies": {}, "modes": {"tree": "0644"},
                     "format_versions": {}}}}),
    {"daemons": DOWN}, "ENVIRONMENT_CHANGED", "permissions")

case("stale-lock", M(
    signals=["lock_held"],
    evidence={"log_lines": ["lock held by pid 999999"],
              "lock": {"path": "/x/tool.lock", "holder_pid": 999999,
                       "age_s": 7200, "cadence_s": 300}}),
    {"daemons": DOWN, "probes": {"lock_holder_alive": False}},
    "OPERATIONAL", "stale_lock")

case("bad-input", M(
    signals=["job_failed"],
    evidence={"log_lines": [
        "ERROR: invalid parameter --window: must be integer, "
        "got 'abc'"]}),
    {"daemons": UP}, "BAD_INPUT")

case("external", M(
    signals=["error_pattern"],
    evidence={"log_lines": ["upstream request failed"],
              "dependency": {"name": "provider-x",
                             "confirmed_down": True}}),
    {"daemons": DOWN}, "EXTERNAL")

case("two-rule-conflict-unknown", M(
    signals=["error_pattern"],
    evidence={"log_lines": [
        "ERROR: invalid parameter --mode: must be fast or slow",
        "Traceback (most recent call last):",
        "  File \"/x/tool.py\", line 9, in run",
        "NameError: name 'regsitry' is not defined"]}),
    {"daemons": DOWN}, "UNKNOWN")

case("no-fault", M(signals=[], evidence={"log_lines": []}),
    {"daemons": UP}, "NO_FAULT")

case("code-bug", M(
    signals=["error_pattern"],
    evidence={"log_lines": [
        "Traceback (most recent call last):",
        "  File \"/x/tool.py\", line 9, in run",
        "KeyError: 'WI-1'"], "unit_state": "failed"}),
    {"daemons": DOWN}, "CODE_BUG")

case("service-down", M(
    signals=["restart_churn", "error_pattern"],
    evidence={"log_lines": [], "unit_state": "failed"}),
    {"daemons": DOWN}, "OPERATIONAL", "service_down")


def main():
    failures = 0
    for name, manifest, journalist, want_cls, want_sub in CASES:
        payload = json.dumps({"manifest": manifest,
                              "journalist": journalist})
        try:
            p = subprocess.run([sys.executable, ENTRY, "--stdin"],
                               input=payload, capture_output=True,
                               text=True, timeout=30)
            diag = json.loads(p.stdout)
            ok = diag.get("classification") == want_cls and \
                (want_sub is None or diag.get("sub_cause") == want_sub) \
                and str(diag.get("rule_set_pin", "")).startswith(
                    "RULESET:00000001@1:")
            detail = f"{diag.get('classification')}/{diag.get('sub_cause')}"
        except Exception as e:
            ok, detail = False, f"error: {e}"
        print(f"CASE {name} {'PASS' if ok else 'FAIL'} must")
        print(f"  detail: {diag.get('classification')}/{diag.get('sub_cause')}")
        failures += 0 if ok else 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
