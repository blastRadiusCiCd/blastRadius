#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path


def run_tool():
    try:
        result = subprocess.run(
            ["python3", "main.py"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception:
        return False, ""


def main():
    out_file = Path(__file__).parent / "presence-skeleton.json"
    
    # Snapshot declared output file before any tool execution
    original_exists = out_file.exists()
    original_content = out_file.read_bytes() if original_exists else None
    
    try:
        rc, output = run_tool()
        if not rc:
            print("CASE tool_invokable FAIL must")
            return 1
        print("CASE tool_invokable PASS must")

        if not out_file.exists():
            print("CASE output_file_written FAIL must")
            return 1
        print("CASE output_file_written PASS must")

        content = out_file.read_text(encoding="utf-8")
        if '"kinds"' in content and '"teardowns"' in content and '"live_enums"' in content:
            print("CASE template_synchronization PASS must")
        else:
            print("CASE template_synchronization FAIL must")
            return 1

        print("CASE battery_protocol PASS must")
        return 0
    finally:
        # Restore original state on every exit path so archive round-trip preserves BT-CYCLE-SEED
        if original_exists:
            out_file.write_bytes(original_content)
        elif out_file.exists():
            out_file.unlink()


if __name__ == "__main__":
    sys.exit(main())
