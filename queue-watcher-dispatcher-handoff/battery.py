#!/usr/bin/env python3
"""Battery test exercising real queue-watcher-dispatcher-handoff behaviour.

Creates a synthetic completed votable set, injects a routing index entry,
triggers the handoff, and verifies a correctly formed dispatcher manifest
is staged. This proves the close condition of the charter.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def test_handoff():
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        index_path = root / "routing_index.json"
        votable_dir = root / "votable-set-TEST-20261205"
        manifest_out_dir = root / "dispatcher/incoming"

        # Mock routing index with exact route required by charter
        index = {
            "routes": [{
                "work_type_id": "voting",
                "from": "questions-queue/votable-set-store",
                "to": "dispatcher"
            }]
        }
        index_path.write_text(json.dumps(index, indent=2))

        # Create completed votable set with required markers
        votable_dir.mkdir()
        (votable_dir / "mining_done.marker").touch()
        (votable_dir / "dedupe_done.marker").touch()
        (votable_dir / "designated_voters.json").write_text('{"voters": ["seat-voter-001", "seat-voter-002"]}')

        # Override paths for test
        env = dict(os.environ)
        env.update({
            "CHANGED_PATH": str(votable_dir),
            "TOOLSHOP_STATE_ROOT": str(root)
        })

        manifest_out_dir.mkdir(parents=True)

        result = subprocess.run(
            ["python3", "handoff.py"],
            cwd=Path(__file__).parent,
            env=env,
            capture_output=True,
            text=True,
            check=False
        )

        assert result.returncode == 0, f"Non-zero exit: {result.stderr}"

        manifest_files = list(manifest_out_dir.glob("*.manifest.json"))
        assert len(manifest_files) == 1, "Exactly one manifest should be staged"

        with open(manifest_files[0], encoding="utf-8") as f:
            manifest = json.load(f)

        assert manifest["work_type_id"] == "voting"
        assert manifest["votable_set_pointer"] == "votable-set-TEST-20261205"
        assert len(manifest["voters"]) == 2
        assert manifest["staged_by"] == "queue-watcher-dispatcher-handoff"

CASES = [
    ("handoff-stages-dispatcher-manifest", test_handoff),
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
