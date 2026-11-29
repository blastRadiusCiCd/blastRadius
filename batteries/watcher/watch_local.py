#!/usr/bin/env python3
"""Local-folder return watcher (work-side variant).

Tracks directive packages through their lifecycle by reading a
local folder mirror only - no network calls, no external CLI
binary, nothing outside the Python standard library. The mirror
root holds two subfolders:

    <root>/INPUT/    packages as filed (names carry ARCH-NNNNNN)
    <root>/OUTPUT/   classification sidecars, return bundles,
                     and INTAKE-ALIVE heartbeat files

Per-package state machine, advanced by folder evidence:

    (unseen) -- package file in INPUT ----------> FILED
    FILED    -- CLASSIFIED sidecar in OUTPUT ----> CLASSIFIED
    *        -- RESULT / RETURN file in OUTPUT --> RETURNED

Every transition is appended once to a transitions log (TSV);
re-running over an unchanged tree records nothing new. State
persists in a JSON file beside the log so the watcher can be
run on any cadence (loop, scheduled task, by hand).

Also carries the feed-liveness flag: the intake posts an
INTAKE-ALIVE heartbeat file to OUTPUT on every cycle. A quiet
feed must never read as a healthy feed - if the newest
heartbeat is older than the threshold, the run flags the feed
STALE; if none exists, NO-HEARTBEAT.

Usage:
    python watch_local.py --root <mirror-root> \
        [--state <state.json>] [--log <transitions.tsv>] \
        [--threshold-min 15]

Defaults: state and log live under <root>/.watcher/.
Exit code 0 on a completed scan (a STALE flag is a report,
not a failure); 2 on a missing/unreadable mirror root.
"""
import argparse, datetime, json, os, re, sys

ARCH_RE = re.compile(r"ARCH-(\d{6})")
HEARTBEAT_RE = re.compile(r"INTAKE-ALIVE-(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})")
STALE_THRESHOLD_MIN = 15  # 3 missed cycles at a 5-minute intake repeat
STATE_ORDER = {"FILED": 1, "CLASSIFIED": 2, "RETURNED": 3}


def _names(folder):
    """File names directly inside folder (missing folder = none)."""
    if not os.path.isdir(folder):
        return []
    return sorted(n for n in os.listdir(folder)
                  if os.path.isfile(os.path.join(folder, n)))


def _read_json(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return json.load(fh)
    except Exception:
        return None


def heartbeat_status(output_names, now=None,
                     threshold_min=STALE_THRESHOLD_MIN):
    """Pure liveness check over OUTPUT file names. Returns
    (state, age_minutes, newest_name): state is LIVE, STALE,
    or NO-HEARTBEAT. The heartbeat time comes from the
    timestamp in the file name."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    best, best_name = None, None
    for name in output_names:
        m = HEARTBEAT_RE.search(name)
        if not m:
            continue
        try:
            ts = datetime.datetime.strptime(
                m.group(1), "%Y-%m-%dT%H:%M:%S").replace(
                tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
        if best is None or ts > best:
            best, best_name = ts, name
    if best is None:
        return ("NO-HEARTBEAT", None, None)
    age = (now - best).total_seconds() / 60.0
    return ("STALE" if age > threshold_min else "LIVE",
            round(age, 1), best_name)


def classify_tree(root):
    """Scan the mirror tree and return the evidence per package:
    {arch_id: {"state": strongest state, "file": evidence name,
               "detail": short string}}."""
    found = {}

    def offer(arch, state, fname, detail=""):
        cur = found.get(arch)
        if cur is None or STATE_ORDER[state] > STATE_ORDER[cur["state"]]:
            found[arch] = {"state": state, "file": fname,
                           "detail": detail}

    for name in _names(os.path.join(root, "INPUT")):
        m = ARCH_RE.search(name)
        if m and "PACKAGE" in name.upper():
            offer("ARCH-" + m.group(1), "FILED", name)

    out_dir = os.path.join(root, "OUTPUT")
    for name in _names(out_dir):
        m = ARCH_RE.search(name)
        if not m:
            continue
        arch = "ARCH-" + m.group(1)
        upper = name.upper()
        if "CLASSIFIED" in upper:
            detail = ""
            if name.lower().endswith(".json"):
                d = _read_json(os.path.join(out_dir, name)) or {}
                detail = str(d.get("classification",
                                   d.get("verdict", "")))[:60]
            offer(arch, "CLASSIFIED", name, detail)
        if "RESULT" in upper or "RETURN" in upper:
            detail = ""
            if name.lower().endswith(".json"):
                d = _read_json(os.path.join(out_dir, name)) or {}
                detail = str(d.get("verdict",
                                   d.get("return_type", "")))[:60]
            offer(arch, "RETURNED", name, detail)
    return found


def scan(root, state_path=None, log_path=None, now=None):
    """One watcher pass over the mirror tree. Records each new
    state transition once, prints the liveness line, and
    returns the list of transition lines recorded this pass."""
    if not os.path.isdir(root):
        raise FileNotFoundError(f"mirror root not found: {root}")
    state_path = state_path or os.path.join(root, ".watcher", "state.json")
    log_path = log_path or os.path.join(root, ".watcher", "transitions.tsv")
    os.makedirs(os.path.dirname(state_path), exist_ok=True)

    state = {}
    if os.path.exists(state_path):
        state = _read_json(state_path) or {}

    out_names = _names(os.path.join(root, "OUTPUT"))
    hb_state, hb_age, hb_name = heartbeat_status(
        out_names, now=now, threshold_min=STALE_THRESHOLD_MIN)
    if hb_state == "LIVE":
        print(f"LIVENESS: LIVE (heartbeat {hb_age} min old, {hb_name})")
    elif hb_state == "STALE":
        print(f"STALE-FEED FLAG: newest heartbeat is {hb_age} min old "
              f"({hb_name}); threshold {STALE_THRESHOLD_MIN} min - "
              f"the feed is quiet because intake is DOWN, not "
              f"because there is no work")
    else:
        print("STALE-FEED FLAG: NO-HEARTBEAT - no INTAKE-ALIVE "
              "heartbeat exists in OUTPUT at all")

    now = now or datetime.datetime.now(datetime.timezone.utc)
    ts = now.isoformat(timespec="seconds")
    new = []
    for arch, ev in sorted(classify_tree(root).items()):
        prev = state.get(arch, {}).get("state")
        if prev == ev["state"]:
            continue
        if prev and STATE_ORDER[ev["state"]] < STATE_ORDER[prev]:
            continue  # never move a package backwards
        line = (f"{ts}\t{arch}\t{prev or 'UNSEEN'}\t{ev['state']}"
                f"\t{ev['file']}\t{ev['detail']}")
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        state[arch] = {"state": ev["state"], "file": ev["file"],
                       "detail": ev["detail"], "ts": ts}
        new.append(line)
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
    for ln in new:
        print("NEW", ln)
    print(f"WATCH: {len(new)} new transition(s)")
    return new


def main(argv=None):
    global STALE_THRESHOLD_MIN
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", required=True,
                    help="local mirror root holding INPUT/ and OUTPUT/")
    ap.add_argument("--state", default=None)
    ap.add_argument("--log", default=None)
    ap.add_argument("--threshold-min", type=int,
                    default=STALE_THRESHOLD_MIN)
    args = ap.parse_args(argv)
    STALE_THRESHOLD_MIN = args.threshold_min
    try:
        scan(args.root, args.state, args.log)
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
