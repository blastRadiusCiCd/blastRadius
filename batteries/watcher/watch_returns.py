#!/usr/bin/env python3
"""Return watcher: notices new bundles in pen OUTPUT, records
their verdicts, and never records the same file twice.
Read-only against the pen.

Also carries the feed-liveness flag (gap class
missing-liveness, GAP-LOG 2026-11-27): the work-side intake
posts an INTAKE-ALIVE heartbeat to OUTPUT on every cycle
(5-minute repeat). A quiet feed must never read as a healthy
feed - if the newest heartbeat is older than the threshold,
the watcher flags the feed STALE on every run until a fresh
heartbeat lands."""
import json, os, re, subprocess, sys, datetime

CLI = "/opt/hatch/bin/hatch_gws_cli"
OUTPUT_ID = "1Q_LQaK-gleXiJI4St2AG5GxJEcpffk7c"
HERE = os.path.dirname(os.path.abspath(__file__))
HEARTBEAT_RE = re.compile(r"INTAKE-ALIVE-(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")
STALE_THRESHOLD_MIN = 15  # 3 missed cycles at the 5-minute intake repeat

def heartbeat_status(files, now=None, threshold_min=STALE_THRESHOLD_MIN):
    """Pure liveness check over an OUTPUT listing. Returns
    (state, age_minutes, newest_name): state is LIVE, STALE,
    or NO-HEARTBEAT. Heartbeat time comes from the timestamp
    in the file name, falling back to modifiedTime."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    best, best_name = None, None
    for f in files:
        m = HEARTBEAT_RE.search(f.get("name", ""))
        ts = None
        if m:
            try:
                ts = datetime.datetime.strptime(
                    m.group(1), "%Y-%m-%dT%H:%M:%S").replace(
                    tzinfo=datetime.timezone.utc)
            except ValueError:
                ts = None
        if ts is None and f.get("modifiedTime") and m:
            try:
                ts = datetime.datetime.strptime(
                    f["modifiedTime"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(
                    tzinfo=datetime.timezone.utc)
            except ValueError:
                ts = None
        if ts is not None and (best is None or ts > best):
            best, best_name = ts, f["name"]
    if best is None:
        return ("NO-HEARTBEAT", None, None)
    age = (now - best).total_seconds() / 60.0
    return ("STALE" if age > threshold_min else "LIVE",
            round(age, 1), best_name)

def cli(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True)
    return r.stdout

def list_output():
    out = cli("drive", "files", "list", "--params",
              json.dumps({"q": f"'{OUTPUT_ID}' in parents and trashed = false",
                          "fields": "files(id,name,modifiedTime)", "pageSize": 100}))
    return json.loads(out).get("files", [])

def fetch(fid):
    out = cli("drive", "files", "get", "--params",
              json.dumps({"fileId": fid, "alt": "media"}))
    try:
        return json.loads(out)
    except Exception:
        return None

def main(state_path=None, log_path=None):
    state_path = state_path or os.path.join(HERE, "seen.json")
    log_path = log_path or os.path.join(HERE, "returns-log.tsv")
    seen = set()
    if os.path.exists(state_path):
        seen = set(json.load(open(state_path)))
    listing = list_output()
    state, age, hb_name = heartbeat_status(listing)
    if state == "LIVE":
        print(f"LIVENESS: LIVE (heartbeat {age} min old, {hb_name})")
    elif state == "STALE":
        print(f"STALE-FEED FLAG: newest heartbeat is {age} min old "
              f"({hb_name}); threshold {STALE_THRESHOLD_MIN} min - "
              f"the feed is quiet because intake is DOWN, not "
              f"because there is no work")
    else:
        print("STALE-FEED FLAG: NO-HEARTBEAT - no INTAKE-ALIVE "
              "heartbeat exists in OUTPUT at all")
    new = []
    for f in listing:
        if f["id"] in seen or "RETURN" not in f["name"]:
            continue
        d = fetch(f["id"]) or {}
        arch = d.get("arch", "?")
        rtype = d.get("return_type", "?")
        subj = str(d.get("subject", ""))[:80]
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        line = f"{ts}\t{f['name']}\t{arch}\t{rtype}\t{subj}"
        with open(log_path, "a") as fh:
            fh.write(line + "\n")
        seen.add(f["id"])
        new.append(line)
    json.dump(sorted(seen), open(state_path, "w"))
    for ln in new:
        print("NEW", ln)
    print(f"WATCH: {len(new)} new return(s)")
    return new

if __name__ == "__main__":
    main()
