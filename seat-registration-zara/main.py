import sys
import json
import os
import argparse

RECORD = {
    "actor_key": "zara",
    "helper_tilde": "~/workspace/custom-connectors/custom.zai/bin/zai.py",
    "helper_abs": "/home/hatch/workspace/custom-connectors/custom.zai/bin/zai.py",
    "default_model": "glm-4.7-flash",
    "env_var": "ZAI_HELPER",
    "models": ["glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash"],
    "burst_command": [
        "python3",
        "/home/hatch/workspace/custom-connectors/custom.zai/bin/zai.py",
        "chat",
        "--model",
        "{model}",
        "--input-file",
        "{payload_file}"
    ],
    "lane_constraints": {
        "serial_only": True,
        "max_concurrent": 1,
        "serial_group": "zara",
        "on_429": "stop_and_pause",
        "parallel": False,
        "free_models_only": True
    },
    "base_config": {
        "timeout": 900,
        "attach_residue": False
    }
}


def validate(record):
    problems = []
    required = {"serial_only", "max_concurrent", "serial_group",
                "on_429", "parallel", "free_models_only"}
    lc = record.get("lane_constraints", {})
    for k in required:
        if k not in lc:
            problems.append(f"missing lane constraint: {k}")
    if record.get("default_model") not in record.get("models", []):
        problems.append("default model on never-route list")
    h, b = render_rows(record)
    for row in (h, b):
        lower = row.lower()
        if any(p in lower for p in ("bearer ", "api_key", "token=", "sk-")):
            problems.append("credential material detected in rendered rows")
    return problems


def render_rows(record):
    lc = record["lane_constraints"]
    flags_parts = [f"env={record['env_var']}"]
    for k, v in lc.items():
        if isinstance(v, bool):
            flags_parts.append(f"{k}={str(v).lower()}")
        else:
            flags_parts.append(f"{k}={v}")
    flags = " ".join(flags_parts)

    helpers = (
        "RTBL:NEW | fleet-dispatcher.helpers | "
        f"{record['actor_key']} | {record['helper_tilde']} | "
        f"{record['default_model']} | {flags} | 1 | RTG:L00 | "
        "G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    )

    cmd_json = json.dumps(record["burst_command"])
    cfg = dict(record["base_config"])
    cfg.update({
        "serial_group": lc["serial_group"],
        "max_concurrent": lc["max_concurrent"],
        "parallel": lc["parallel"],
        "free_models_only": lc["free_models_only"],
        "on_429": lc["on_429"],
        "models": record["models"]
    })
    cfg_json = json.dumps(cfg, separators=(",", ":"), sort_keys=True)

    burst = (
        "RTBL:NEW | seat-burst.seats | "
        f"{record['actor_key']} | command | {cmd_json} | "
        f"{cfg_json} | 1 | RTG:L00 | "
        "G-32-REGISTRATION@2026-12-06 | 2026-12-06T00:00:00Z"
    )
    return helpers, burst


def _table_actor(line):
    if not line or not line.strip().startswith("RTBL:"):
        return None, None
    fields = [f.strip() for f in line.split("|")]
    if len(fields) < 3:
        return None, None
    return fields[1], fields[2]


def _normalized(row_text):
    fields = [f.strip() for f in row_text.split("|")]
    return "|".join(fields[1:]).strip()


def apply_to_index(index_path, record):
    problems = validate(record)
    if problems:
        for p in problems:
            print(p)
        sys.exit(2)

    helpers_row, burst_row = render_rows(record)
    target_rows = [helpers_row, burst_row]
    tables = ["fleet-dispatcher.helpers", "seat-burst.seats"]

    if not os.path.exists(index_path):
        open(index_path, "w").close()

    with open(index_path, "r") as f:
        original_content = f.read()
    lines = original_content.splitlines(keepends=True)

    # First pass: detect any conflict on either table
    for i, new_row in enumerate(target_rows):
        table = tables[i]
        actor = record["actor_key"]
        for line in lines:
            t, a = _table_actor(line)
            if t == table and a == actor:
                if _normalized(line) != _normalized(new_row):
                    print("CONFLICT detected")
                    sys.exit(3)
                break

    # No conflicts: append only rows that are absent
    changed = False
    for i, new_row in enumerate(target_rows):
        table = tables[i]
        actor = record["actor_key"]
        present = any(_table_actor(line)[0] == table and
                      _table_actor(line)[1] == actor for line in lines)
        if not present:
            lines.append(new_row + "\n")
            changed = True

    if changed:
        with open(index_path, "w") as f:
            f.writelines(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--index")
    args = parser.parse_args()

    if not args.apply:
        problems = validate(RECORD)
        if problems:
            for p in problems:
                print(p)
            sys.exit(2)
        h, b = render_rows(RECORD)
        print(h)
        print(b)
        print("VALIDATION ok")
        sys.exit(0)

    if not args.index:
        print("index path required with --apply")
        sys.exit(1)
    apply_to_index(args.index, RECORD)
    sys.exit(0)


if __name__ == "__main__":
    main()
