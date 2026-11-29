REASON = "seat"
def dispatch_log(actor, item_id, event):
    row = {"ts": "t", "item_id": item_id, "event": event}
    append_jsonl("other-log.jsonl", row)
