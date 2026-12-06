import sys
import json
import os
import re
from datetime import datetime

def now():
    return datetime.utcnow().isoformat() + "Z"

def find_workspace():
    current = os.path.abspath(os.path.dirname(__file__))
    while current and current != os.path.sep:
        if os.path.isdir(os.path.join(current, "indexes", "system")):
            return current
        current = os.path.dirname(current)
    return os.environ.get("FILE_REG_ROOT", os.getcwd())

def get_index_dir():
    if "WRENCH_INDEX_DIR" in os.environ:
        return os.environ["WRENCH_INDEX_DIR"]
    workspace = find_workspace()
    return os.path.join(workspace, "indexes", "system")

def refuse(reason, request=None):
    response = {
        "outcome": "REFUSED",
        "action": "register_file",
        "reason": reason
    }
    print(json.dumps(response))
    return response

def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r") as f:
            request = json.load(f)
    else:
        request = json.load(sys.stdin)

    if request.get("action") != "register_file":
        return refuse("action must be register_file")

    if not request.get("cites_episode") or not request.get("filing_id"):
        return refuse("cites_episode and filing_id are required", request)

    f = request.get("file")
    if not isinstance(f, dict):
        f = {k: request.get(k) for k in ("path", "description", "readable", "origin")}

    path = f.get("path") or ""
    desc = f.get("description")
    readable = f.get("readable")
    origin = f.get("origin") or request.get("filing_id")

    if (not isinstance(path, str) or not (path.startswith("phone:") or path.startswith("ymfm:"))) \
            or not isinstance(desc, str) or not desc \
            or any(c in desc for c in "|\n\r") \
            or readable not in (0, 1) \
            or not isinstance(origin, str) or not origin:
        return refuse("register_file: requires file.path (phone:/ymfm:), description (non-empty, no | or newline), readable (0/1), origin, cites_episode, filing_id", request)

    acl_path = os.path.join(get_index_dir(), "file-index.acl")
    try:
        with open(acl_path) as fh:
            facl = fh.read()
    except OSError:
        facl = ""

    rows = []
    for ln in facl.splitlines():
        if ln.strip() and "|" in ln and ln.startswith("FILE:"):
            rows.append([x.strip() for x in ln.split("|")])

    for fields in rows:
        if len(fields) >= 8 and fields[1] == path and fields[4] == "0":
            if fields[2] == desc and fields[3] == str(readable):
                response = {"outcome": "ALREADY", "action": "register_file", "key": fields[0]}
                print(json.dumps(response))
                return response
            return refuse(f"register_file: path {path!r} already registered at {fields[0]} with different fields; a changed registration is a new filing, never an overwrite", request)

    nums = [int(r[0].split(":")[1], 16) for r in rows if re.fullmatch(r"FILE:[0-9A-Fa-f]{8}", r[0])]
    key = f"FILE:{(max(nums) + 1 if nums else 1):08X}"

    root = os.environ.get("FILE_REG_ROOT") or find_workspace()
    rest = path.split(":", 1)[1]
    if rest.startswith("~/"):
        rest = rest[2:]
        candidate = os.path.join(root, rest)
    elif rest.startswith("/"):
        candidate = rest
    else:
        candidate = os.path.join(root, rest.lstrip("./"))

    if not os.path.isfile(candidate):
        return refuse(f"register_file: file does not exist at resolved path {candidate}", request)

    stem = os.path.splitext(os.path.basename(candidate))[0]
    if readable == 0 and stem != key:
        return refuse(f"register_file: readable=0 requires the filename to be the key only ({key}); got stem {stem!r} (RULE-ALL-010)", request)
    if readable == 1 and re.fullmatch(r"FILE:[0-9A-Fa-f]{8}", stem):
        return refuse("register_file: readable=1 requires a descriptive filename, not a bare FILE: key (RULE-ALL-010)", request)

    for fields in rows:
        if len(fields) > 0 and fields[0] == key and fields[4] == "0":
            return refuse("allocated key already taken by active row", request)

    line = " | ".join([
        key, path, desc, str(readable), "0", "ACTIVE",
        f"{origin} via the-wrench-file-registration", now()
    ]) + "\n"

    with open(acl_path, "a") as fh:
        fh.write(line)

    with open(acl_path) as fh:
        folded = {}
        for ln in fh.read().splitlines():
            if ln.startswith("FILE:") and "|" in ln:
                fl = [x.strip() for x in ln.split("|")]
                if fl:
                    folded[fl[0]] = fl

    got = folded.get(key)
    if (not got or got[1] != path or got[2] != desc or got[3] != str(readable)
            or not os.path.isfile(candidate)):
        return refuse("register_file: read-back verification failed after append", request)

    tool_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        log_entry = {
            "actor": "the-wrench-file-registration",
            "event": "index_append",
            "action": "register_file",
            "name": path,
            "slot": key,
            "cites_episode": request["cites_episode"],
            "filing_id": request["filing_id"]
        }
        with open(os.path.join(tool_dir, "register.log"), "a") as logf:
            logf.write(json.dumps(log_entry) + "\n")
    except Exception:
        pass

    response = {"outcome": "WRITTEN", "action": "register_file", "key": key}
    print(json.dumps(response))
    return response

if __name__ == "__main__":
    main()
