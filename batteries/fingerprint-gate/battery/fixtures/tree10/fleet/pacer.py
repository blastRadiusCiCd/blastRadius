RESERVATION_FIELDS = ("reservation_id", "item_id", "attempt_id", "seat",
                      "partition", "amount_usd", "state")
def reserve(item_id):
    append_jsonl("reservations.jsonl", {"seat": "grok", "item_id": item_id})
