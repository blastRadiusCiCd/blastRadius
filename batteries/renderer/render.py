#!/usr/bin/env python3
"""Form renderer: one work item, two renderings.
Rex-form = directive prose (ARCH package). System-form = a
bus envelope directory the validator can judge. Authored
once, from a single item file; routing picks the form."""
import json, os, sys, datetime

def rex_form(item):
    s = item["sections"]
    lines = [item["arch_id"], "FROM: ROBERT", f"TO: {item.get('to', 'REX')}",
             f"SUBJECT: {item['subject']}", "",
             "PREREQUISITE: " + s["prerequisite"], "",
             s["body"], "",
             "RETURN: " + s["return"], "",
             "BOUNDARIES: " + s["boundaries"], ""]
    if item.get("tool_drop"):
        lines += [f"BATTERY: {item['battery']}", ""]
    lines += ["APPROVED: ROBERT", ""]
    return "\n".join(lines)

def sys_form(item, outdir):
    os.makedirs(outdir, exist_ok=True)
    env = {"id": item["arch_id"], "kind": item["kind"],
           "route": item["route"], "risk": item["risk"],
           "created": item.get("created") or
             datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "payload": {"subject": item["subject"], "body": item["sections"]["body"]}}
    name = os.path.basename(os.path.normpath(outdir))
    if name != item["arch_id"]:
        raise SystemExit("envelope id must equal the folder name")
    with open(os.path.join(outdir, "package.json"), "w", newline="\n") as fh:
        json.dump(env, fh, indent=2)
        fh.write("\n")
    return outdir

if __name__ == "__main__":
    item = json.load(open(sys.argv[1]))
    mode = sys.argv[2]
    if mode == "--rex":
        sys.stdout.write(rex_form(item))
    elif mode == "--sys":
        sys_form(item, sys.argv[3])
        print("system-form written:", sys.argv[3])
    else:
        raise SystemExit("usage: render.py ITEM --rex | --sys OUTDIR-named-ID")
