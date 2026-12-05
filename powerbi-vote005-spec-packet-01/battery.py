#!/usr/bin/env python3
"""
Battery test for powerbi-vote005-spec-packet-01.
Exercises real behaviour of the spec generator.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

def test_generates_all_nine_specs():
    with tempfile.TemporaryDirectory() as tmpdir:
        outdir = Path(tmpdir) / "specs"
        result = subprocess.run(
            ["python3", "main.py", "--output-dir", str(outdir)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent
        )
        
        assert result.returncode == 0, f"Process failed: {result.stderr}"
        assert "Successfully generated 9 specifications" in result.stdout
        
        generated = list(outdir.glob("spec-QUEUE-*.md"))
        assert len(generated) == 9, f"Expected 9 specs, got {len(generated)}"
        
        for spec in generated:
            content = spec.read_text()
            assert "## VERSIONING" in content
            assert "## INTEGRATIONS" in content
            assert "## NUMBERS CHECKLIST" in content
            assert "## COVERAGE LEDGER" in content
            assert "CRITERIA LINE" in content
            assert "powerbi-vote005-spec-packet-01 tool" in content

def test_manifest_is_valid():
    manifest = Path("manifest.json").read_text()
    assert '"author_seat": "grok"' in manifest
    assert '"destinations": ["phone"]' in manifest
    assert '"replaces": "tsb-manual-20261205004948"' in manifest

CASES = [
    ("manifest-is-valid", test_manifest_is_valid),
    ("generates-all-nine-specs", test_generates_all_nine_specs),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as e:
            failed += 1
            print(f"CASE {name} FAIL must")
            print(f"  {type(e).__name__}: {e}")
        else:
            print(f"CASE {name} PASS must")
    sys.exit(1 if failed else 0)
