#!/usr/bin/env python3
import sys
import json
import os
import re

RECORD = {
    "actor_key": "jensen",
    "helper_tilde": "~/workspace/custom-connectors/custom.nvidia-nim/bin/nvidia_nim.py",
    "helper_abs": "/home/hatch/workspace/custom-connectors/custom.nvidia-nim/bin/nvidia_nim.py",
    "default_model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "env_var": "NVIDIA_NIM_HELPER",
    "never_route": [
        "meta/llama-3.3-70b-instruct",
        "openai/gpt-oss-20b",
        "google/gemma-3-12b-it"
    ],
    "lane_constraints": {
        "max_rpm": 40,
        "daily_req_cap": 10000,
        "models_perishable": True,
        "reverify_default_before_route": True,
        "failover_only_to_verified": True,
        "free_endpoint_only": True
    },
    "burst_command": [
        "python3",
        "/home/hatch/workspace/custom-connectors/custom.nvidia-nim/bin/nvidia_nim.py",
        "chat",
        "--model",
        "{model}",
        "--input-file",
        "{payload_file}"
    ]
}


def _normalize_row(row_text):
    if "|" not in row_text:
        return row_text.strip()
    after_first = row_text.split("|", 1)[1]
    return after_first.strip()


def _contains_credential(text):
    t = text.lower()
    if any(p in t for p in ["bearer ", "api_key", "token=", "sk-"]):
        return True
    if re.search(r"(?:[A-Za-z0-9+/]{40,}|[0-9a-fA-F]{32,})", text):
        return True
    return False


def render_rows(record):
    actor = record["actor_key"]
    helper_t = record["helper_tilde"]
    model = record["default_model"]
    env = record["env_var"]
    constraints = record["lane_constraints"]

    flag_parts = [f"env={env}"] + [
        f"{k}={str(v).lower() if isinstance(v, bool) else v}"
        for k, v in constraints.items()
    ]
    flags = " ".join(flag_parts)

    helpers_row = (
        f"RTBL:NEW | fleet-dispatcher.helpers | {actor} | {helper_t} | {model} | "
        f"{flags} | 1 | RTG:L00 | G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    )

    cmd_json = json.dumps(record["burst_command"], separators=(",", ":"))
    config = {"timeout": 900, "attach_residue": False}
    config.update(constraints)
    config_json = json.dumps(config, separators=(",", ":"))

    burst_row = (
        f"RTBL:NEW | seat-burst.seats | {actor} | command | {cmd_json} | "
        f"{config_json} | 1 | RTG:L00 | G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    )

    return [helpers_row, burst_row]


def validate(record):
    problems = []
    default_model = record.get("default_model")
    if default_model in record.get("never_route", []):
        problems.append("default model is on never-route list")
    constraints = record.get("lane_constraints", {})
    required = [
        "max_rpm",
        "daily_req_cap",
        "models_perishable",
        "reverify_default_before_route",
        "failover_only_to_verified",
        "free_endpoint_only",
    ]
    for r in required:
        if r not in constraints:
            problems.append(f"missing lane-constraint field: {r}")
    rows = render_rows(record)
    for row in rows:
        if _contains_credential(row):
            problems.append("credential-shaped string detected in rendered rows")
    return problems


def apply_to_index(index_path):
    problems = validate(RECORD)
    if problems:
        for p in problems:
            print(p)
        sys.exit(2)

    rows = render_rows(RECORD)
    helpers_row = rows[0]
    burst_row = rows[1]
    helpers_norm = _normalize_row(helpers_row)
    burst_norm = _normalize_row(burst_row)

    if not os.path.exists(index_path):
        with open(index_path, "w") as f:
            f.write(helpers_row + "\n" + burst_row + "\n")
        print("VALIDATION ok")
        return

    with open(index_path) as f:
        content = f.read()
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    has_conflict = False
    has_helpers = False
    has_burst = False

    for line in lines:
        if not line or line.startswith("#"):
            continue
        norm = _normalize_row(line)
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        table = parts[1]
        actor = parts[2]
        if table == "fleet-dispatcher.helpers" and actor == RECORD["actor_key"]:
            if norm == helpers_norm:
                has_helpers = True
            else:
                has_conflict = True
        elif table == "seat-burst.seats" and actor == RECORD["actor_key"]:
            if norm == burst_norm:
                has_burst = True
            else:
                has_conflict = True

    if has_conflict:
        print("CONFLICT: existing row for this actor differs from rendered row")
        print("Refusing apply - file left unchanged")
        sys.exit(3)

    if has_helpers and has_burst:
        print("Rows already present and identical")
        print("VALIDATION ok")
        sys.exit(0)

    to_append = []
    if not has_helpers:
        to_append.append(helpers_row)
    if not has_burst:
        to_append.append(burst_row)

    with open(index_path, "a") as f:
        if content and not content.endswith("\n"):
            f.write("\n")
        for row in to_append:
            f.write(row + "\n")

    print("Successfully appended missing row(s)")
    print("VALIDATION ok")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--apply":
        if len(sys.argv) < 4 or sys.argv[2] != "--index":
            print("usage: python3 main.py --apply --index <path>")
            sys.exit(1)
        apply_to_index(sys.argv[3])
    else:
        problems = validate(RECORD)
        if problems:
            for p in problems:
                print(p)
            sys.exit(2)
        rows = render_rows(RECORD)
        for r in rows:
            print(r)
        print("VALIDATION ok")
        sys.exit(0)


if __name__ == "__main__":
    main()
