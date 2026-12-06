import sys
import subprocess
import json
import re
from pathlib import Path
import hashlib

def parse_summary_line(line):
    match = re.search(
        r'(FINDINGS \d+|CLEAN) \(ruleset (RULESET:00000002@2:[0-9a-f]+), mode (\w+), (?:rules \d+, )?checks (\d+)\)',
        line
    )
    if match:
        verdict_part = match.group(1)
        ruleset = match.group(2)
        mode = match.group(3)
        checks = int(match.group(4))
        findings = int(verdict_part.split()[1]) if verdict_part.startswith('FINDINGS') else 0
        return {'verdict_part': verdict_part, 'ruleset': ruleset, 'mode': mode, 'checks': checks, 'findings': findings}
    return None

def run_with_mode(mode):
    this_dir = Path(__file__).resolve().parent
    result = subprocess.run([sys.executable, "main.py", "--mode", mode], cwd=this_dir, capture_output=True, text=True, check=False)
    summary_parsed = None
    json_parsed = None
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith('{'):
            try:
                json_parsed = json.loads(stripped)
                continue
            except json.JSONDecodeError:
                pass
        parsed = parse_summary_line(stripped)
        if parsed:
            summary_parsed = parsed
    return result.returncode, summary_parsed, json_parsed

def compute_sha256(file_path):
    return hashlib.sha256(file_path.read_bytes()).hexdigest()

def main():
    this_dir = Path(__file__).resolve().parent
    rc_event, summary_event, json_event = run_with_mode("event")
    event_pass = (
        rc_event in (0, 1)
        and summary_event is not None
        and summary_event.get("mode") == "event"
        and summary_event.get("checks", 0) >= 100
        and json_event is not None
        and json_event.get("checks") == summary_event.get("checks")
        and json_event.get("mode") == "event"
    )
    print(f"CASE event_mode_real {'PASS' if event_pass else 'FAIL'} must")

    rc_full, summary_full, json_full = run_with_mode("full")
    full_pass = (
        rc_full in (0, 1)
        and summary_full is not None
        and summary_full.get("mode") == "full"
        and (not event_pass or summary_full.get("checks", 0) > summary_event.get("checks", 0))
    )
    print(f"CASE full_mode_real {'PASS' if full_pass else 'FAIL'} must")

    rc_event2, summary_event2, _ = run_with_mode("event")
    out_json_path = this_dir / "auditor-out.json"
    out_pass = False
    if out_json_path.exists():
        try:
            with open(out_json_path) as f:
                out_data = json.load(f)
            if (summary_event2 is not None and
                out_data.get("checks") == summary_event2.get("checks") and
                out_data.get("ruleset") == summary_event2.get("ruleset") and
                len(out_data.get("findings") or []) == summary_event2.get("findings")):
                out_pass = True
        except Exception:
            pass
    print(f"CASE out_json_real {'PASS' if out_pass else 'FAIL'} must")

    manifest_path = this_dir / "staging-manifest.json"
    manifest_pass = False
    if manifest_path.exists():
        try:
            with open(manifest_path) as f:
                manifest = json.load(f)
            sandbox_auditor = this_dir / ".sandbox" / "home" / "workspace" / "toolshop" / "auditor" / "auditor.py"
            if sandbox_auditor.exists():
                sandbox_sha = compute_sha256(sandbox_auditor)
                if (manifest.get("source_host") == "phone" and
                    manifest.get("exercised_copy") == "phone" and
                    manifest.get("tree") and len(str(manifest.get("tree", ""))) > 0 and
                    manifest.get("fingerprint_match") is True and
                    manifest.get("auditor_sha256") == sandbox_sha):
                    manifest_pass = True
        except Exception:
            pass
    print(f"CASE staging_manifest {'PASS' if manifest_pass else 'FAIL'} must")

    if event_pass and full_pass and out_pass and manifest_pass:
        sys.exit(0)
    sys.exit(1)

if __name__ == "__main__":
    main()
