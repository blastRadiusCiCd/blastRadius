#!/usr/bin/env python3
"""Battery for transcript-audit-extension (CASE protocol).

Preserves the author battery's 2026-12-04 sample test; python ->
sys.executable (no `python` on this VM). One author assertion was
wrong against the tool's actual contract: a turn whose first tool
call is a direct lookup DOES raise index-read-first, so the corrected
assertion checks that defect is present for the violating turn and
absent for the compliant turn (per-defect turn_id).
"""
import json, sys, tempfile
from pathlib import Path
from subprocess import run

HERE = Path(__file__).parent

def run_audit(transcript_data):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(transcript_data, f, indent=2); tp = Path(f.name)
    out_path = HERE/"test_defects.json"
    try:
        r = run([sys.executable, "audit_transcript.py", "--transcript", str(tp),
                 "--output", str(out_path)], capture_output=True, text=True, cwd=HERE)
        assert r.returncode == 0, f"Tool failed:\n{r.stderr}"
        return json.loads(out_path.read_text())
    finally:
        tp.unlink(missing_ok=True); out_path.unlink(missing_ok=True)

SAMPLE = [
    {"id": "turn-voice-01", "timestamp": "2026-12-04T19:45:12Z",
     "question": "Review the rules index please.",
     "tool_calls": [{"tool_name": "rules-index", "args": {"action": "read"}}]},
    {"id": "turn-voice-02", "timestamp": "2026-12-04T19:47:33Z",
     "question": "How is the compliance count looking right now?",
     "tool_calls": [{"tool_name": "grep", "args": {"pattern": "compliance"}}]},
    {"id": "turn-voice-03", "timestamp": "2026-12-04T19:50:01Z",
     "question": "Show me the current status.",
     "tool_calls": [{"tool_name": "read-file", "args": {"path": "status.log"}},
                    {"tool_name": "journalist", "args": {"view": "compliance"}}]},
]

def t_sample():
    defects = run_audit(SAMPLE)
    checks = [d["check"] for d in defects]
    assert "view-bypass" in checks, "Should flag mechanical view-bypass on turn-voice-02"
    assert any(d["check"] == "index-read-first" and d["turn_id"] == "turn-voice-02" for d in defects)
    assert not any(d["turn_id"] == "turn-voice-01" for d in defects), "Compliant turn must produce no defect"

def t_empty():
    assert run_audit([]) == []

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    ok = [case("sample-2026-12-04-patterns", t_sample), case("empty-transcript", t_empty)]
    sys.exit(0 if all(ok) else 1)
