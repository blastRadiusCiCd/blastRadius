# spine-ledger — Motion Ledger sole-writer tools

Build step 1 of the Motion Spine: an append-only Motion Ledger, its
sole writer, and a read-only status tool. No actuation.

## Ledger

- Path: `~/workspace/agent-system-notes/spine/motion-ledger.tsv`
- Format: tab-separated, exactly 6 columns per row —
  `ts  writer_id  kind  item_id  sha256  note`
- Append-only. Rows are never edited or deleted.

## Kinds (allowlist)

- `FILED_PACKAGE`
- `RESULT_ADMITTED`
- `TOOL_COMMITTED`
- `MOTION_ARTIFACT`

Any other kind is rejected before anything is written.

## Writer rule

- Sole writer id: `spine-ledger`
- `ledger_append.py` is the only tool that writes the ledger.
- An append carrying any other writer id is rejected (exit non-zero,
  no row written).
- Appends hold an exclusive flock and fsync before returning.
- A torn or invalid line already in the ledger (including a last
  line with no trailing newline) fails loud as `LEDGER TORN`:
  appends and status both exit non-zero and nothing is written.

## Invoke

Append one row:

```
python3 ~/workspace/toolshop/spine-ledger/ledger_append.py \
  --writer-id spine-ledger \
  --kind TOOL_COMMITTED \
  --item-id <item-id> \
  --sha256 <64 lowercase hex> \
  --note "<note>"
```

Status (row count by kind, last row, watermark age):

```
python3 ~/workspace/toolshop/spine-ledger/motion_status.py
```

Battery (acceptance checks; destructive tests run on temp copies):

```
python3 ~/workspace/toolshop/spine-ledger/battery.py
```

Both tools accept `--ledger <path>` to operate on a copy instead of
the real ledger (the battery uses this).
