import json
import tempfile
import textwrap
from pathlib import Path
import sys

import runner_fix
import bt_guard

def main():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        stub_path = tmp_path / "smoke_stub.py"
        marker = "smoke-stderr-marker-9a4f2e1d"
        stub_code = textwrap.dedent(f"""
            import sys
            sys.stderr.write('{marker}\\n')
            sys.stderr.flush()
            sys.exit(3)
        """)
        stub_path.write_text(stub_code)
        
        work_dir = tmp_path / "work"
        work_dir.mkdir()
        meta_dir = tmp_path / "meta"
        
        ok, report = runner_fix.run_cycle(
            work_dir, meta_dir, "smoke-test",
            bt_engine=str(stub_path), timeout_s=30
        )
        
        problems = " ".join(report.get("problems", [""]))
        if (not ok and "rc=3" in problems and marker in problems):
            print(f"cycle-runner-fix ready: tmp_base={runner_fix.CYCLE_TMP_BASE}")
            print("smoke verdict: captured rc=3 + stderr marker as class s")
            print("self-demonstration passed")
            return 0
        else:
            print("smoke test failed")
            print(report)
            return 1

if __name__ == "__main__":
    sys.exit(main())
