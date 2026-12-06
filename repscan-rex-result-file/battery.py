#!/usr/bin/env python3
"""Battery for repscan-rex-result-file (CASE protocol).
Preserves the author battery's behaviour test.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

def t_processing():
    sample = {"kind": "rex-activity", "subject": "rex-result-file",
              "fingerprint": "2858b14f8d2b3ccc", "architecture_id": "ARCH-000080",
              "summary": "All tests passed", "results": ["pass", "pass", "pass"]}
    with tempfile.TemporaryDirectory() as tmp:
        tp = Path(tmp); inp = tp/"input-result.json"; outd = tp/"output"
        inp.write_text(json.dumps(sample, indent=2))
        r = subprocess.run(["bash", "entry.sh", str(inp), str(outd)],
                           capture_output=True, text=True, check=True)
        assert "successfully processed" in r.stdout
        n = json.loads((outd/"normalized_result.json").read_text())
        m = json.loads((outd/"processing_metadata.json").read_text())
        assert n["intake_tool"] == "repscan-rex-result-file"
        assert n["kind"] == "rex-activity" and n["subject"] == "rex-result-file"
        assert "intake_timestamp" in n
        assert m["tool"] == "repscan-rex-result-file"
        assert m["original_fingerprint"] == "2858b14f8d2b3ccc"
        assert m["status"] == "validated_and_normalized"

def case(name, fn):
    try:
        fn(); print(f"CASE {name} PASS must"); return True
    except Exception as e:
        print(f"CASE {name} FAIL must ({e})"); return False

if __name__ == "__main__":
    sys.exit(0 if case("rex-result-file-processing", t_processing) else 1)
