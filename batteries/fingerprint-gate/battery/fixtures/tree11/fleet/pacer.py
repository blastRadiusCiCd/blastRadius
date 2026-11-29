NOTE = "seat"
def reserve(item_id):
    append_jsonl("other.jsonl", {"item_id": item_id})
