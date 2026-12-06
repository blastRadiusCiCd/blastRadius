#!/usr/bin/env python3
"""repscan-rex-defect-other main entry point.

Deterministically processes rex-activity records of subject 'rex-defect-other'
and emits a standardized disposition that routes the case to the phone queue.
Only Python standard library is used.
"""

import json
import sys
from pathlib import Path


def process_activity(input_path: str = "rex-activity.json",
                    output_path: str = "disposition.json") -> None:
    input_file = Path(input_path)
    if not input_file.exists():
        print(f"Error: Input file {input_file} not found.", file=sys.stderr)
        sys.exit(1)

    with open(input_file, encoding="utf-8") as f:
        activity = json.load(f)

    if (activity.get("kind") != "rex-activity" or
            activity.get("subject") != "rex-defect-other"):
        print("Error: Input is not a rex-defect-other activity.",
              file=sys.stderr)
        sys.exit(2)

    disposition = {
        "kind": "disposition",
        "subject": "rex-defect-other",
        "action": "route",
        "destination": "phone",
        "reason": "unclassified-defect",
        "fingerprint": activity.get("fingerprint", "029c41b3fbe0a0c1"),
        "note": "This rex defect did not match any specialized defect handler. Manual review required via phone queue.",
        "source_id": activity.get("id") or activity.get("fingerprint"),
        "processed_by": "repscan-rex-defect-other"
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(disposition, f, indent=2, ensure_ascii=False)

    print(f"Successfully processed rex-defect-other activity. "
          f"Disposition written to {output_path}.")


if __name__ == "__main__":
    process_activity()
