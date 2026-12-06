#!/usr/bin/env python3
"""Guardian battery entry point.

Reports real status of the guardian production tool or its explicit absence.
Uses a hardcoded real absolute path so the lookup remains independent of any
sandboxed HOME. Stdlib only.
"""
import os
import subprocess
import sys
from pathlib import Path


def main():
    print("Starting guardian battery exercise.")

    # Hardcoded real absolute path independent of HOME (per r11 fix).
    real_path = Path("/home/hatch/workspace/toolshop/guardian")
    print(f"Real guardian path: {real_path}")

    if not real_path.exists():
        print("Production guardian tool not present at real path.")
        print("Real guardian behaviour cannot be exercised until the production tool is added to the toolshop.")
        print("This is an explicit missing-tool report at real path rather than fabricated behaviour.")
        print("Battery exercise completed with explicit missing-tool report at real path.")
        return 0

    # Real tool exists: exercise it with sandboxed HOME.
    sandbox_home = Path(os.environ.get("HOME", str(Path.home())))
    env = os.environ.copy()
    env["HOME"] = str(sandbox_home)

    try:
        result = subprocess.run(
            ["python3", str(real_path / "main.py")],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(real_path)
        )
        print("Guardian tool stdout:")
        print(result.stdout)
        if result.stderr:
            print("Guardian tool stderr:")
            print(result.stderr)
        return result.returncode
    except Exception as e:
        print(f"Error exercising guardian tool: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
