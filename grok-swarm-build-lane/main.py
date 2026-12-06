#!/usr/bin/env python3
import json
import sys
import time
import os
import errno
import hashlib
from pathlib import Path
from datetime import datetime


def get_tool_dir():
    return Path(__file__).parent


def get_state_dir():
    state = get_tool_dir() / "swarm-state"
    state.mkdir(parents=True, exist_ok=True)
    return state


def get_claims_dir():
    claims = get_state_dir() / "claims"
    claims.mkdir(parents=True, exist_ok=True)
    return claims


def get_eq5():
    return "=" * 5


def get_file_header():
    return get_eq5() + " FILE: "


def get_end_header():
    return get_eq5() + " END FILE " + get_eq5()


def init_chunks(chunks_path):
    with open(chunks_path, encoding="utf-8") as f:
        chunks = json.load(f)
    pool_path = get_state_dir() / "pool.json"
    pool_path.write_text(json.dumps(chunks, indent=2), encoding="utf-8")
    for chunk in chunks:
        print(f"CHUNK {chunk.get('id', chunk)} available")
    return 0


def claim(chunk_id, worker_id, lease_seconds=300):
    claims_dir = get_claims_dir()
    claim_path = claims_dir / f"{chunk_id}.claim"
    try:
        fd = os.open(str(claim_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        data = {
            "chunk": chunk_id,
            "worker": worker_id,
            "acquired": datetime.utcnow().isoformat(),
            "expires": time.time() + lease_seconds,
            "heartbeat": time.time()
        }
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
        print(f"CLAIMED {chunk_id} {worker_id}")
        return 0
    except OSError as e:
        if e.errno != errno.EEXIST:
            print(f"CLAIM-ERROR {chunk_id}")
            return 1
        if not claim_path.exists():
            print(f"CLAIMED-ELSEWHERE {chunk_id}")
            return 2
        try:
            data = json.loads(claim_path.read_text(encoding="utf-8"))
            if time.time() > data.get("expires", 0):
                data["worker"] = worker_id
                data["acquired"] = datetime.utcnow().isoformat()
                data["expires"] = time.time() + lease_seconds
                data["heartbeat"] = time.time()
                claim_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
                print(f"RECLAIMED {chunk_id} {worker_id}")
                return 0
            else:
                print(f"CLAIMED-ELSEWHERE {chunk_id}")
                return 2
        except Exception:
            print(f"CLAIMED-ELSEWHERE {chunk_id}")
            return 2


def heartbeat(chunk_id, worker_id):
    claim_path = get_claims_dir() / f"{chunk_id}.claim"
    if not claim_path.exists():
        print(f"NO-CLAIM {chunk_id}")
        return 2
    try:
        data = json.loads(claim_path.read_text(encoding="utf-8"))
        if data.get("worker") != worker_id:
            print(f"NOT-OWNER {chunk_id}")
            return 2
        data["heartbeat"] = time.time()
        data["expires"] = time.time() + 300
        claim_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"HEARTBEAT {chunk_id}")
        return 0
    except Exception:
        print(f"HEARTBEAT-ERROR {chunk_id}")
        return 2


def coverage():
    pool_path = get_state_dir() / "pool.json"
    if not pool_path.exists():
        return 0
    try:
        chunks = json.loads(pool_path.read_text(encoding="utf-8"))
        claims_dir = get_claims_dir()
        now = time.time()
        for chunk in chunks:
            cid = chunk.get("id", chunk) if isinstance(chunk, dict) else chunk
            claim_path = claims_dir / f"{cid}.claim"
            if claim_path.exists():
                try:
                    data = json.loads(claim_path.read_text(encoding="utf-8"))
                    if now > data.get("expires", 0):
                        print(f"COVERAGE {cid} expired")
                        print(f"STALL {cid}")
                    else:
                        print(f"COVERAGE {cid} claimed")
                except Exception:
                    print(f"COVERAGE {cid} available")
                    print(f"STALL {cid}")
            else:
                print(f"COVERAGE {cid} available")
                print(f"STALL {cid}")
    except Exception:
        pass
    return 0


def extract_file_sections(text):
    sections = {}
    marker = get_file_header()
    end_marker = get_end_header()
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith(marker):
            path = line[len(marker):].strip()
            i += 1
            content_lines = []
            while i < len(lines):
                line = lines[i].rstrip()
                if line.startswith(end_marker):
                    i += 1
                    break
                content_lines.append(lines[i])
                i += 1
            sections[path] = "\n".join(content_lines).rstrip("\n")
            continue
        i += 1
    return sections


def materialize_artifact(sections, target_dir):
    target_dir.mkdir(parents=True, exist_ok=True)
    for relpath, content in sections.items():
        target = target_dir / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def append_ledger(chunk_id, outcome, file_count=None):
    ledger = get_state_dir() / "coverage-ledger.jsonl"
    call_id = f"call-{int(time.time())}-{hashlib.sha256(str(time.time()).encode()).hexdigest()[:8]}"
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "chunk": chunk_id,
        "call_id": call_id,
        "outcome": outcome
    }
    if file_count is not None:
        entry["files"] = file_count
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def build(chunk_id, worker_id, response_path):
    claim_path = get_claims_dir() / f"{chunk_id}.claim"
    if not claim_path.exists():
        print(f"BUILD-FAIL {chunk_id} no-claim")
        append_ledger(chunk_id, "build-fail")
        return 2
    try:
        data = json.loads(claim_path.read_text(encoding="utf-8"))
        if data.get("worker") != worker_id or time.time() > data.get("expires", 0):
            print(f"BUILD-FAIL {chunk_id} claim-invalid")
            append_ledger(chunk_id, "build-fail")
            return 2
    except Exception:
        print(f"BUILD-FAIL {chunk_id} claim-invalid")
        append_ledger(chunk_id, "build-fail")
        return 2

    resp_path = Path(response_path)
    if not resp_path.exists():
        print(f"BUILD-FAIL {chunk_id} no-response-file")
        append_ledger(chunk_id, "build-fail")
        return 3

    text = resp_path.read_text(encoding="utf-8")
    if not text or not text.strip():
        fail_data = {
            "reason": "empty return",
            "size": 0,
            "timestamp": datetime.utcnow().isoformat()
        }
        fail_path = get_state_dir() / f"build-failure-{chunk_id}.json"
        fail_path.write_text(json.dumps(fail_data, indent=2), encoding="utf-8")
        print(f"BUILD-FAIL {chunk_id} empty-return")
        append_ledger(chunk_id, "build-fail")
        return 3

    sections = extract_file_sections(text)
    if not sections or "manifest.json" not in sections:
        reason = "section-less return" if sections else "no-sections"
        fail_data = {
            "reason": reason,
            "size": len(text),
            "sections_found": len(sections),
            "timestamp": datetime.utcnow().isoformat()
        }
        fail_path = get_state_dir() / f"build-failure-{chunk_id}.json"
        fail_path.write_text(json.dumps(fail_data, indent=2), encoding="utf-8")
        print(f"BUILD-FAIL {chunk_id} {reason}")
        append_ledger(chunk_id, "build-fail")
        return 3

    build_dir = get_state_dir() / "builds" / chunk_id
    materialize_artifact(sections, build_dir)
    n = len(sections)
    print(f"BUILD-OK {chunk_id} {n} files")
    append_ledger(chunk_id, "built", n)
    return 0


def print_usage():
    print("Usage: python3 main.py <command> [args]")
    print("  init-chunks <chunks.json>")
    print("  claim <chunk-id> <worker-id> [lease-seconds]")
    print("  heartbeat <chunk-id> <worker-id>")
    print("  coverage")
    print("  build <chunk-id> <worker-id> <response-file>")
    return 1


def main(argv):
    if len(argv) < 2:
        return print_usage()

    cmd = argv[1]
    if cmd == "init-chunks":
        if len(argv) < 3:
            return 1
        return init_chunks(argv[2])
    elif cmd == "claim":
        if len(argv) < 4:
            return 1
        lease = int(argv[4]) if len(argv) > 4 else 300
        return claim(argv[2], argv[3], lease)
    elif cmd == "heartbeat":
        if len(argv) < 4:
            return 1
        return heartbeat(argv[2], argv[3])
    elif cmd == "coverage":
        return coverage()
    elif cmd == "build":
        if len(argv) < 5:
            return 1
        return build(argv[2], argv[3], argv[4])
    else:
        return print_usage()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
