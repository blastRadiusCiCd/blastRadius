#!/usr/bin/env python3
"""Battery for autofeeder-fix-free-results-automation (CASE protocol).

Preserves the author battery's assertions: adapter free-results files are
consolidated, exact-line duplicates removed, the canonical file written,
and the S12 marker recorded.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = Path(__file__).parent / "main.py"


def case_consolidates_and_records_s12():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        adapter_dir = tmp / "adapter_outputs"
        adapter_dir.mkdir()
        ladder_root = tmp / "ladder"
        ladder_root.mkdir(parents=True)
        # Adapter layout per the tool's discovery contract: one subdir
        # per adapter, each holding a file named free-results.jsonl.
        # (The author battery placed adapter-named files directly in the
        # adapter dir, which the tool's exact-name discovery never
        # matches, and its third file was not an exact-line duplicate.)
        for sub, body in (
            ("groq", '{"id":1,"source":"groq","result":"free"}\n'
                     '{"id":2,"source":"groq","result":"free2"}\n'),
            ("cami", '{"id":3,"source":"cami","result":"free3"}\n'),
            ("tom", '{"id":2,"source":"groq","result":"free2"}\n'),  # exact duplicate line
        ):
            d = adapter_dir / sub
            d.mkdir()
            (d / "free-results.jsonl").write_text(body)
        result = subprocess.run(
            [sys.executable, str(ENTRY),
             "--adapter-dir", str(adapter_dir),
             "--ladder-root", str(ladder_root)],
            capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"tool exit {result.returncode}: {result.stderr}"
        assert "wrote 3 unique result line(s)" in result.stdout
        assert "S12 recorded" in result.stdout
        output_file = ladder_root / "results" / "free-results.jsonl"
        assert output_file.exists()
        content = output_file.read_text()
        assert content.count("free") == 3
        assert '"id":1' in content and '"id":3' in content
        assert (ladder_root / "state" / "S12.complete").exists()


CASES = [("consolidates-and-records-s12", case_consolidates_and_records_s12)]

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
