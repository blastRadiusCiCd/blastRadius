#!/usr/bin/env python3
"""Store-side issuer for the authority gate.

This is the ONLY writer of the evidence stores. The checker
(authority_check.py) reads the stores read-only and has no minting path;
that separation is the point of the design: a package cannot mint its own
evidence, and neither can anything in the filing path.

Commands:
    init                        create an empty store (registry + ledger)
    add-class TOKEN             extend the action-class vocabulary
    add-rule                    register a standing rule at rev 1 (or the
                                next rev when no active rev exists)
    revise-rule                 supersede the current rev with a new rev
    revoke-rule                 mark the current rev of a rule revoked
    mint-ow                     issue an owner-word id into the ledger
    mint-cr                     issue a continuation-record id into the ledger
    revoke --id <OW-...|CR-...> revoke a ledger row
    list                        show vocabulary, rules, and ledger ids

Usage: authority_mint.py [--store <dir>] <command> [options]
"""

import argparse
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import authority_store as store

DEFAULT_CLASSES = ["QUEUE_STATUS", "EXECUTE"]


def _fail(msg):
    print("ERROR %s" % msg, file=sys.stderr)
    return 2


def cmd_init(args):
    os.makedirs(args.store, exist_ok=True)
    if os.path.exists(store.registry_path(args.store)):
        return _fail("store already initialized at %s" % args.store)
    registry = {"classes": list(DEFAULT_CLASSES), "rules": []}
    store.save_registry(args.store, registry)
    open(store.ledger_path(args.store), "a", encoding="utf-8").close()
    print("initialized store at %s (classes: %s)"
          % (args.store, ", ".join(DEFAULT_CLASSES)))
    return 0


def cmd_add_class(args):
    registry = store.load_registry(args.store)
    token = args.token
    if token in registry.setdefault("classes", []):
        print("class %s already in vocabulary" % token)
        return 0
    registry["classes"].append(token)
    registry["classes"].sort()
    store.save_registry(args.store, registry)
    print("class %s added to vocabulary" % token)
    return 0


def _split_classes(text):
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def cmd_add_rule(args):
    registry = store.load_registry(args.store)
    existing = store.rules_for(registry, args.ruleid)
    current = store.current_rule(registry, args.ruleid)
    if current is not None and current.get("status") == "active":
        return _fail("rule %s already has an active rev %d; use revise-rule"
                     % (args.ruleid, current["rev"]))
    rev = (max([r["rev"] for r in existing]) + 1) if existing else 1
    row = {
        "ruleid": args.ruleid,
        "rev": rev,
        "classes": _split_classes(args.classes),
        "effective_from": args.effective_from,
        "effective_to": args.effective_to,
        "status": "active",
        "superseded_by": None,
    }
    row["content_hash"] = store.row_hash(row)
    registry.setdefault("rules", []).append(row)
    store.save_registry(args.store, registry)
    print("SR-%s@%d" % (args.ruleid, rev))
    return 0


def cmd_revise_rule(args):
    registry = store.load_registry(args.store)
    current = store.current_rule(registry, args.ruleid)
    if current is None:
        return _fail("no such rule: %s" % args.ruleid)
    if current.get("status") != "active":
        return _fail("rule %s current rev %d is %s, not active"
                     % (args.ruleid, current["rev"], current.get("status")))
    new_rev = current["rev"] + 1
    current["status"] = "superseded"
    current["superseded_by"] = new_rev
    current["content_hash"] = store.row_hash(current)
    row = {
        "ruleid": args.ruleid,
        "rev": new_rev,
        "classes": _split_classes(args.classes) if args.classes
                   else list(current.get("classes", [])),
        "effective_from": args.effective_from,
        "effective_to": args.effective_to,
        "status": "active",
        "superseded_by": None,
    }
    row["content_hash"] = store.row_hash(row)
    registry["rules"].append(row)
    store.save_registry(args.store, registry)
    print("SR-%s@%d" % (args.ruleid, new_rev))
    return 0


def cmd_revoke_rule(args):
    registry = store.load_registry(args.store)
    current = store.current_rule(registry, args.ruleid)
    if current is None:
        return _fail("no such rule: %s" % args.ruleid)
    current["status"] = "revoked"
    current["content_hash"] = store.row_hash(current)
    store.save_registry(args.store, registry)
    print("rule %s rev %d revoked" % (args.ruleid, current["rev"]))
    return 0


def cmd_mint_ow(args):
    issued = store.parse_ts(args.at) if args.at else None
    if issued is None:
        from datetime import datetime, timezone
        issued = datetime.now(timezone.utc).replace(microsecond=0)
    prefix = "OW-" + issued.strftime("%Y%m%dT%H%M%SZ") + "-"
    ledger = store.load_ledger(args.store)
    seq = 0
    for row in ledger:
        rid = row.get("id", "")
        if rid.startswith(prefix):
            try:
                seq = max(seq, int(rid[len(prefix):]))
            except ValueError:
                pass
    new_id = "%s%04d" % (prefix, seq + 1)
    valid_from = store.fmt_ts(issued)
    if args.valid_to:
        valid_to = store.fmt_ts(store.parse_ts(args.valid_to))
    else:
        valid_to = store.fmt_ts(issued + timedelta(days=args.valid_days))
    row = {
        "id": new_id,
        "type": "OW",
        "issued_ts": valid_from,
        "scope_kind": args.scope_kind,
        "scope_value": args.scope_value,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "revoked": False,
    }
    row["content_hash"] = store.row_hash(row)
    store.append_ledger(args.store, row)
    print(new_id)
    return 0


def cmd_mint_cr(args):
    new_id = "CR-" + args.run_id
    ledger = store.load_ledger(args.store)
    if store.find_ledger_row(ledger, new_id) is not None:
        return _fail("id %s already issued" % new_id)
    from datetime import datetime, timezone
    issued = store.parse_ts(args.at) if args.at \
        else datetime.now(timezone.utc).replace(microsecond=0)
    row = {
        "id": new_id,
        "type": "CR",
        "run_id": args.run_id,
        "issued_ts": store.fmt_ts(issued),
        "prior_run_id": args.prior_run_id,
        "prior_evidence_ids": _split_classes(args.prior_evidence),
        "authorized_classes": _split_classes(args.classes),
        "prior_status": args.prior_status,
        "closed_authorized": args.prior_status == "authorized",
        "revoked": False,
    }
    row["content_hash"] = store.row_hash(row)
    store.append_ledger(args.store, row)
    print(new_id)
    return 0


def cmd_revoke(args):
    ledger = store.load_ledger(args.store)
    row = store.find_ledger_row(ledger, args.id)
    if row is None:
        return _fail("no ledger row with id %s" % args.id)
    row["revoked"] = True
    row["content_hash"] = store.row_hash(row)
    store.save_ledger(args.store, ledger)
    print("%s revoked" % args.id)
    return 0


def cmd_list(args):
    registry = store.load_registry(args.store)
    ledger = store.load_ledger(args.store)
    print("classes: %s" % ", ".join(registry.get("classes", [])))
    for row in registry.get("rules", []):
        print("rule SR-%s@%d status=%s classes=%s window=[%s, %s)"
              % (row["ruleid"], row["rev"], row["status"],
                 ",".join(row.get("classes", [])),
                 row.get("effective_from"), row.get("effective_to")))
    for row in ledger:
        print("ledger %s type=%s revoked=%s"
              % (row["id"], row.get("type"), row.get("revoked")))
    return 0


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(prog="authority_mint.py",
                                     description=__doc__)
    parser.add_argument("--store", default=os.path.join(here, "store"),
                        help="store directory (default: ./store)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create an empty store")
    p = sub.add_parser("add-class", help="extend the class vocabulary")
    p.add_argument("token")
    p = sub.add_parser("add-rule", help="register a standing rule")
    p.add_argument("--ruleid", required=True)
    p.add_argument("--classes", required=True,
                   help="comma-separated authorized action classes")
    p.add_argument("--effective-from", default=None)
    p.add_argument("--effective-to", default=None)
    p = sub.add_parser("revise-rule", help="supersede a rule with a new rev")
    p.add_argument("--ruleid", required=True)
    p.add_argument("--classes", default=None,
                   help="comma-separated; default keeps the current set")
    p.add_argument("--effective-from", default=None)
    p.add_argument("--effective-to", default=None)
    p = sub.add_parser("revoke-rule", help="revoke a rule's current rev")
    p.add_argument("--ruleid", required=True)
    p = sub.add_parser("mint-ow", help="issue an owner-word id")
    p.add_argument("--scope-kind", required=True,
                   choices=["package_id", "action_class"])
    p.add_argument("--scope-value", required=True)
    p.add_argument("--at", default=None,
                   help="issuance timestamp, ISO-8601 (default: now, UTC)")
    p.add_argument("--valid-days", type=int, default=30,
                   help="validity window length in days (default: 30)")
    p.add_argument("--valid-to", default=None,
                   help="explicit validity end, ISO-8601 (overrides "
                        "--valid-days)")
    p = sub.add_parser("mint-cr", help="issue a continuation-record id")
    p.add_argument("--run-id", required=True)
    p.add_argument("--prior-run-id", required=True)
    p.add_argument("--classes", required=True,
                   help="comma-separated authorized action classes")
    p.add_argument("--prior-evidence", default=None,
                   help="comma-separated evidence ids of the prior run")
    p.add_argument("--prior-status", default="authorized",
                   choices=["authorized", "open"],
                   help="how the prior run closed (default: authorized)")
    p.add_argument("--at", default=None,
                   help="issuance timestamp, ISO-8601 (default: now, UTC)")
    p = sub.add_parser("revoke", help="revoke an OW or CR ledger row")
    p.add_argument("--id", required=True)
    sub.add_parser("list", help="show the store contents")

    args = parser.parse_args(argv)
    handlers = {
        "init": cmd_init,
        "add-class": cmd_add_class,
        "add-rule": cmd_add_rule,
        "revise-rule": cmd_revise_rule,
        "revoke-rule": cmd_revoke_rule,
        "mint-ow": cmd_mint_ow,
        "mint-cr": cmd_mint_cr,
        "revoke": cmd_revoke,
        "list": cmd_list,
    }
    try:
        return handlers[args.command](args)
    except (OSError, ValueError) as exc:
        return _fail(str(exc))


if __name__ == "__main__":
    sys.exit(main())
