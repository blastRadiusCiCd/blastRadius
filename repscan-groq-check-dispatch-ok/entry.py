#!/usr/bin/env python3
import json
import sys
from datetime import datetime
from pathlib import Path

def process(record):
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    if record.get("kind") != "checker-activity":
        raise ValueError("kind must be checker-activity")
    if record.get("subject") != "groq-check-dispatch-ok":
        raise ValueError("subject must be groq-check-dispatch-ok")

    payload = record.get("payload", {})
    result = {
        "kind": "repscan-result",
        "subject": "groq-check-dispatch-ok",
        "status": "ok",
        "fingerprint": record.get("fingerprint", "3391cd57163baff3"),
        "groq_response": {
            "model": payload.get("model"),
            "tokens": {
                "prompt": payload.get("prompt_tokens", 0),
                "completion": payload.get("completion_tokens", 0)
            }
        },
        "processed_at": datetime.utcnow().isoformat() + "Z",
        "replaced": "repetition-scanner/checker-activity"
    }

    log_dir = Path.home() / "workspace" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "repscan-groq-check-dispatch-ok.log"

    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "fingerprint": result["fingerprint"],
        "status": "ok",
        "prompt_tokens": result["groq_response"]["tokens"]["prompt"],
        "completion_tokens": result["groq_response"]["tokens"]["completion"]
    }
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")

    return result


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1 and sys.argv[1] not in ("-", "--stdin"):
            with open(sys.argv[1], encoding="utf-8") as f:
                record = json.load(f)
        else:
            record = json.load(sys.stdin)

        result = process(record)
        print(json.dumps(result))
        sys.exit(0)
    except Exception as e:
        print(json.dumps({"status": "failed", "error": str(e)}))
        sys.exit(1)
