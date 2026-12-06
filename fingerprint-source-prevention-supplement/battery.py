#!/usr/bin/env python3
"""Battery for fingerprint-source-prevention-supplement (CASE protocol).

Preserves the author battery's three cases: (a) a newly authored clean
sample passes, (b) seeded old-style source is caught, (c) tool-internal
scanner files are reported EXCEPTED, never silently passed. The author
battery's case-(a) fixture itself carried gated strings (it named the
very classes it asserted absent, including a word the tool's own pattern
list forbids), so the fixture is now genuinely clean text; the assertion
is unchanged.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "fingerprint_prevention.py"


def run_prevention(artifact_dir):
    return subprocess.run(
        [sys.executable, str(ENTRY), str(artifact_dir)],
        capture_output=True, text=True, timeout=60)


def case_clean_new_artifact():
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "new_clean_sample.py").write_text(
            '# Neutral header\n'
            'def process(data):\n'
            '    return data\n')
        result = run_prevention(root)
        assert result.returncode == 0, f"Clean artifact failed:\n{result.stdout}"
        assert "EXCEPTED" not in result.stdout
        assert "FORBIDDEN" not in result.stdout


def case_old_style_caught():
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "old_style.py").write_text(
            '# Phoenix byline\n'
            '# DRAFT - Phoenix working copy only, NOT authoritative\n'
            'seat = "builder-seat"\n')
        result = run_prevention(root)
        assert result.returncode != 0, "Old style was not caught"
        assert any("FORBIDDEN" in line for line in result.stdout.splitlines()), \
            "Did not report FORBIDDEN"


def case_exception_reported():
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        (root / "fingerprint_scan.py").write_text(
            "# Phoenix pattern definition\nseat = 'internal'\n")
        result = run_prevention(root)
        assert result.returncode == 0, "Exception case should pass"
        assert any("EXCEPTED" in line for line in result.stdout.splitlines()), \
            "Did not report EXCEPTED"


CASES = [
    ("clean-new-artifact", case_clean_new_artifact),
    ("old-style-caught", case_old_style_caught),
    ("exception-reported", case_exception_reported),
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
