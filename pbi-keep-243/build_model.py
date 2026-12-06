#!/usr/bin/env python3
"""
Entry point for pbi-keep-243.

Generates a Power BI semantic model using Tabular Editor CLI from a structured
JSON specification exactly as defined in JEWEL-SPEC-243. Uses only Python
standard library + subprocess call to the configured Tabular Editor CLI.
"""
import subprocess
import sys
import json
from pathlib import Path
from typing import Optional


def main(spec_path: Optional[str] = None) -> int:
    if spec_path is None:
        spec_path = "spec.json"

    spec_file = Path(spec_path)
    if not spec_file.exists():
        print(f"ERROR: Specification file not found: {spec_file}", file=sys.stderr)
        return 1

    try:
        with open(spec_file, encoding="utf-8") as f:
            spec = json.load(f)

        # Ensure output directory exists
        output_dir = Path("generated")
        output_dir.mkdir(exist_ok=True)

        # Tabular Editor CLI invocation matching the pattern established in
        # the completed Jewel specification (model JSON → BIM).
        cli_cmd = [
            "TabularEditor",
            str(spec_file.absolute()),
            "-save", "model.bim",
            "-quiet"
        ]

        result = subprocess.run(
            cli_cmd,
            capture_output=True,
            text=True,
            check=True,
            timeout=300
        )

        # Success marker required by born-terminable contract
        (output_dir / "success.marker").touch()

        print("pbi-keep-243: Model generation completed successfully.")
        if result.stdout:
            print(result.stdout)

        return 0

    except subprocess.CalledProcessError as e:
        print(f"Tabular Editor CLI failed:\n{e.stderr}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in specification: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error in pbi-keep-243: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
