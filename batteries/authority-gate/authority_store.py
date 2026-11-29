"""Shared store access for the authority gate.

Two stores live under a store directory:

- standing-rules.json : the standing-rule registry. Holds the action-class
  vocabulary plus one row per (ruleid, rev). Versioned; a rule changes only
  by a registry write carrying a new rev.
- issued-ids.jsonl    : the append-only issued-ids ledger for owner-word
  (OW) and continuation-record (CR) evidence. One JSON object per line.
  Issuance appends; revocation flips the row's revoked flag in place and is
  a store-writer action only.

Every store row carries a content_hash (sha256 over the row's canonical
JSON without the hash field). The checker recomputes it at resolution time;
a mismatch means the row was tampered with outside the store writer.

The checker reads these stores read-only. Only authority_mint.py writes.
"""

import hashlib
import json
import os
import secrets
import time
from datetime import datetime, timezone

REGISTRY_NAME = "standing-rules.json"
LEDGER_NAME = "issued-ids.jsonl"

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def gen_ulid():
    """Time-ordered unique id for checker runs (ULID-shaped, stdlib only)."""
    ms = int(time.time() * 1000)
    chars = []
    v = ms
    for _ in range(10):
        chars.append(_CROCKFORD[v & 31])
        v >>= 5
    head = "".join(reversed(chars))
    rand = int.from_bytes(secrets.token_bytes(10), "big")
    chars = []
    for _ in range(16):
        chars.append(_CROCKFORD[rand & 31])
        rand >>= 5
    return head + "".join(reversed(chars))


def row_hash(row):
    payload = {k: v for k, v in row.items() if k != "content_hash"}
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def verify_row_hash(row):
    stored = row.get("content_hash")
    return bool(stored) and stored == row_hash(row)


def parse_ts(text):
    """Parse an ISO-8601 timestamp ('Z' suffix ok) to an aware UTC datetime.

    None passes through as None (open window bound)."""
    if text is None:
        return None
    t = str(text).strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    dt = datetime.fromisoformat(t)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fmt_ts(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def registry_path(store_dir):
    return os.path.join(store_dir, REGISTRY_NAME)


def ledger_path(store_dir):
    return os.path.join(store_dir, LEDGER_NAME)


def load_registry(store_dir):
    with open(registry_path(store_dir), "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_registry(store_dir, registry):
    with open(registry_path(store_dir), "w", encoding="utf-8") as fh:
        json.dump(registry, fh, indent=2, sort_keys=True)
        fh.write("\n")


def load_ledger(store_dir):
    rows = []
    path = ledger_path(store_dir)
    if not os.path.exists(path):
        return rows
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def append_ledger(store_dir, row):
    with open(ledger_path(store_dir), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


def save_ledger(store_dir, rows):
    with open(ledger_path(store_dir), "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


def find_ledger_row(rows, row_id):
    for row in rows:
        if row.get("id") == row_id:
            return row
    return None


def rules_for(registry, ruleid):
    return [r for r in registry.get("rules", []) if r.get("ruleid") == ruleid]


def current_rule(registry, ruleid):
    rows = rules_for(registry, ruleid)
    if not rows:
        return None
    return max(rows, key=lambda r: r.get("rev", 0))


def find_rule(registry, ruleid, rev):
    for row in rules_for(registry, ruleid):
        if row.get("rev") == rev:
            return row
    return None
