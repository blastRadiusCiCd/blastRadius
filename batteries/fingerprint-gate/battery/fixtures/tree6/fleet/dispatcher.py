def dispatch_log(actor, item_id, event):
    row = {"ts": "t", "seat": actor, "item_id": item_id, "event": event}
    append_jsonl("dispatch-log.jsonl", row)
