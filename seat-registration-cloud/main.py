import sys
import json
import argparse
import os

RECORD = {
    "actor": "cloud",
    "helper_tilde": "~/workspace/custom-connectors/custom.cloudflare/bin/cloudflare.py",
    "env_var": "CLOUDFLARE_HELPER",
    "default_model": "@cf/meta/llama-3.2-3b-instruct",
    "never_route": ["@cf/meta/llama-3.2-1b-instruct"],
    "command": ["api", "POST", "/accounts/{account}/ai/run/{model}"],
    "lane_constraints": {
        "lane": "overflow_short_check_only",
        "daily_neuron_cap": 10000,
        "budget_reset": "00:00 UTC",
        "primary_checker": False,
        "checker": "no",
        "burst_fanout": False,
        "stop_when_budget_exhausted": True
    }
}

def validate(record):
    problems = []
    if record.get("default_model") in record.get("never_route", []):
        problems.append("default model is deprecated")
    constraints = record.get("lane_constraints", {})
    required = [
        "lane", "daily_neuron_cap", "budget_reset", "primary_checker",
        "checker", "burst_fanout", "stop_when_budget_exhausted"
    ]
    for key in required:
        if key not in constraints:
            problems.append(f"missing lane-constraint field: {key}")
    try:
        rows = render_rows(record)
        for row in rows:
            if any(pat in row for pat in ["Bearer ", "api_key", "token=", "sk-"]):
                problems.append("credential material detected in rows")
    except Exception:
        problems.append("cannot render rows")
    return problems

def render_rows(record):
    actor = record["actor"]
    helper = record["helper_tilde"]
    model = record["default_model"]
    env = record["env_var"]
    cons = record["lane_constraints"]
    flags_parts = [
        f"env={env}",
        f"lane={cons['lane']}",
        f"daily_neuron_cap={cons['daily_neuron_cap']}",
        f'budget_reset="{cons["budget_reset"]}"',
        f"primary_checker={str(cons['primary_checker']).lower()}",
        f"checker={cons['checker']}",
        f"burst_fanout={str(cons['burst_fanout']).lower()}",
        f"stop_when_budget_exhausted={str(cons['stop_when_budget_exhausted']).lower()}"
    ]
    flags = " ".join(flags_parts)
    helpers_row = f"RTBL:NEW | fleet-dispatcher.helpers | {actor} | {helper} | {model} | {flags} | 1 | RTG:L00 | G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    cmd_json = json.dumps(record["command"], separators=(',', ':'))
    config = {
        "invocation": "api",
        "path": "/accounts/{account}/ai/run/{model}",
        "timeout": 900,
        "attach_residue": False
    }
    config.update(cons)
    config_json = json.dumps(config, separators=(',', ':'))
    burst_row = f"RTBL:NEW | seat-burst.seats | {actor} | command | {cmd_json} | {config_json} | 1 | RTG:L00 | G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    return [helpers_row, burst_row]

def apply_to_index(index_path, rows):
    if not os.path.exists(index_path):
        with open(index_path, 'w') as f:
            f.write('\n'.join(rows) + '\n')
        return 0
    with open(index_path, 'r') as f:
        original = f.read()
    original_lines = original.splitlines()
    actor = RECORD["actor"]
    helpers_table = "fleet-dispatcher.helpers"
    seats_table = "seat-burst.seats"
    existing_helpers = None
    existing_burst = None
    for line in original_lines:
        if f"| {helpers_table} | {actor} |" in line or f"|{helpers_table}|{actor}|" in line:
            existing_helpers = line.strip()
        if f"| {seats_table} | {actor} |" in line or f"|{seats_table}|{actor}|" in line:
            existing_burst = line.strip()
    rendered_helpers = rows[0]
    rendered_burst = rows[1]
    def normalize(r):
        if r.startswith("RTBL:"):
            return '|'.join(r.split('|')[1:]).strip()
        return r.strip()
    norm_rendered_h = normalize(rendered_helpers)
    norm_rendered_b = normalize(rendered_burst)
    # Judge each table independently per the per-row refusal clause.
    conflict_in_helpers = False
    conflict_in_burst = False
    if existing_helpers is not None:
        norm_existing_h = normalize(existing_helpers)
        if norm_existing_h != norm_rendered_h:
            conflict_in_helpers = True
    if existing_burst is not None:
        norm_existing_b = normalize(existing_burst)
        if norm_existing_b != norm_rendered_b:
            conflict_in_burst = True
    if conflict_in_helpers or conflict_in_burst:
        return 3
    # No conflict in either table. Append only rows whose tables are absent.
    # Both present and identical = no change (idempotent).
    to_append = []
    if existing_helpers is None:
        to_append.append(rendered_helpers)
    if existing_burst is None:
        to_append.append(rendered_burst)
    if to_append:
        to_write = original.rstrip('\n') + '\n' + '\n'.join(to_append) + '\n'
        with open(index_path, 'w') as f:
            f.write(to_write)
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="seat registration tool")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--index", help="path to the index file")
    args = parser.parse_args()
    problems = validate(RECORD)
    if problems:
        for p in problems:
            print(p)
        sys.exit(2)
    rows = render_rows(RECORD)
    for r in rows:
        print(r)
    if not args.apply:
        print("VALIDATION ok")
        sys.exit(0)
    if not args.index:
        print("index path required for --apply")
        sys.exit(1)
    exit_code = apply_to_index(args.index, rows)
    if exit_code == 3:
        print("conflict refused")
        sys.exit(3)
    sys.exit(0)
