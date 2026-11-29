# Authority Gate — verifiable-authority checker

A filing-path gate. A package moves only if code resolves at least one
outside-evidence reference for it. Self-claim does not count: an in-body
`APPROVED:` line is ignored and is never evidence.

## What a package must carry

Exact header lines:

```
PACKAGE_ID: ARCH-NNNNNN
ACTION_CLASS: <token>
OUTSIDE_EVIDENCE: <type> <id>
```

- `PACKAGE_ID` must equal the filename stem
  (`ARCH-000107-PACKAGE.txt` → `ARCH-000107`).
- `ACTION_CLASS` is a single token from the class vocabulary held in the
  standing-rule registry. An unknown token fails closed.
- `OUTSIDE_EVIDENCE` type is exactly one of `OW`, `SR`, `CR`. At least one
  line is required; if several are present, **every** one must resolve and
  cover the declared class. One forged line fails the package.
- IDs are store-issued. A package cannot mint one, and the checker cannot
  either — issuance lives only in `authority_mint.py`.

ID forms:

| Type | Form | Store |
|---|---|---|
| OW | `OW-YYYYMMDDTHHMMSSZ-<seq>` | issued-ids ledger (owner-word rows) |
| SR | `SR-<ruleid>@<rev>` | standing-rule registry |
| CR | `CR-<runid>` | issued-ids ledger (continuation rows) |

## Usage

```
python3 authority_check.py check <package-file> [--store <dir>]
                               [--now <iso-ts>] [--log-dir <dir>] [--no-log]
```

- Exit `0`: prints `PASS <package_id> class=<class> evidence=<refs>`.
- Exit `1`: prints one `REJECT <code> <detail>` line per defect found
  (all defects are reported, not just the first).
- Exit `2`: operational error (unreadable package or store).

Every run appends one row to a filing log (default `./logs/`):
`filing-accept-log.jsonl` on a pass, `filing-reject-log.jsonl` on a
reject. A row carries the timestamp, a checker-run id, package id, action
class, status, the reject code(s) (first code is the primary
`reason_code`), the evidence refs cited, and the store revisions read.

## Reject codes

| Code | Meaning |
|---|---|
| `NO_OUTSIDE_EVIDENCE` | No `OUTSIDE_EVIDENCE` line at all. |
| `MALFORMED_REF` | Missing/malformed `PACKAGE_ID` or `ACTION_CLASS`, or an evidence line/id that does not parse. |
| `ID_MISMATCH` | `PACKAGE_ID` does not equal the filename stem. |
| `UNRESOLVED_REF` | The cited id is absent from its store, fails its content-hash check, has the wrong type, or (CR) does not close an authorized prior run / has been revoked. No fall-through to another store. |
| `STALE_RULE` | SR cited at a superseded or revoked rev, or outside its effective window; OW revoked or outside its validity window. |
| `CLASS_MISMATCH` | The declared class is not in the registry vocabulary, or is not an exact member of the cited rule's authorized class set. No prefix or similarity matching. |
| `SCOPE_MISMATCH` | OW names a different package or a different class than declared; CR does not carry the declared class forward. |

## Store model

Plain files under `store/` (override with `--store`):

- `standing-rules.json` — the registry. Holds the class vocabulary
  (`classes`) and one row per (ruleid, rev): authorized class set,
  `effective_from` / `effective_to` window, `status`
  (active/superseded/revoked), `superseded_by`, and a `content_hash`.
  Seeded vocabulary: `QUEUE_STATUS`, `EXECUTE`. Seeded rule: `queue` —
  rev 1 superseded, rev 2 active, authorizing `QUEUE_STATUS`, effective
  from 2026-01-01, open-ended.
- `issued-ids.jsonl` — the append-only ledger for OW and CR rows. OW rows
  carry a scope (exactly one `package_id`, or exactly one `action_class`),
  a validity window, and a revoked flag. CR rows carry the prior run id,
  the prior run's closing status, and the authorized class set carried
  forward. Seeded empty: no OW or CR id exists until the store writer
  issues one.

Every row's `content_hash` is a sha256 over the row's canonical JSON. The
checker recomputes it at resolution time; a row edited outside the store
writer fails resolution (`UNRESOLVED_REF`). That is the tamper tripwire:
authority lives in the store rows, never in a package's description of
them.

## Issuing evidence (store side only)

```
python3 authority_mint.py [--store <dir>] init
python3 authority_mint.py [--store <dir>] add-class TOKEN
python3 authority_mint.py [--store <dir>] add-rule --ruleid queue --classes QUEUE_STATUS [--effective-from TS] [--effective-to TS]
python3 authority_mint.py [--store <dir>] revise-rule --ruleid queue [--classes ...]
python3 authority_mint.py [--store <dir>] revoke-rule --ruleid queue
python3 authority_mint.py [--store <dir>] mint-ow --scope-kind package_id|action_class --scope-value <v> [--at TS] [--valid-days N | --valid-to TS]
python3 authority_mint.py [--store <dir>] mint-cr --run-id R --prior-run-id P --classes A,B [--prior-status authorized|open]
python3 authority_mint.py [--store <dir>] revoke --id <OW-...|CR-...>
python3 authority_mint.py [--store <dir>] list
```

Notes:

- `mint-ow` allocates the seq for its timestamp prefix from the ledger,
  so ids are unique and monotone per second. Default validity window is
  30 days from issuance; override with `--valid-to`.
- `revise-rule` marks the current rev superseded and writes the next rev
  as active in one registry write. Old revs stay in the registry so a
  stale citation resolves to a known-superseded row (`STALE_RULE`) rather
  than a mystery.
- Revoking a ledger row flips its `revoked` flag in place (a store-writer
  action) and recomputes its hash; issuance remains append-only.

## Plugging into the ARCH filing path

Run the checker on every package after it is received and before it is
enqueued for execution:

1. The package writer assembles the package with its `PACKAGE_ID`,
   `ACTION_CLASS`, and `OUTSIDE_EVIDENCE` lines. The evidence row must
   already exist in a store — written beforehand by the store's own
   writer (an owner-word row from the owner channel, a registry write, or
   a continuation row written when a prior run closed authorized).
2. The filing path runs
   `authority_check.py check <package-file>` (default store/log dirs, or
   explicit `--store` / `--log-dir`).
3. Exit `0` → enqueue the package. The accept is already logged.
4. Exit non-zero → **do not enqueue**. Return the reject output to the
   filer; the reject is already in the reject log. A reject is final for
   that package body: fix the evidence in the store or file a new
   package — never edit a rejected body into compliance and never wait
   for in-session approval. The checker makes zero owner-channel calls on
   both the accept and reject paths.

## Battery

```
python3 battery/run_battery.py
```

Builds a throwaway store through `authority_mint.py` with fixed
timestamps (issued ids are known constants), runs the checker over the 14
fixture packages in `battery/fixtures/` at a fixed evaluation time, and
asserts exit codes, exact reject-code sets, and the filing-log row counts.
Covers: valid OW / SR / CR passes, package-scoped OW pass, in-body
`APPROVED:`-only, stem mismatch, malformed ref, unissued id, stale rev,
class mismatch (rule set and vocabulary), one-forged-line-among-many,
wrong-package OW scope, and a missing `PACKAGE_ID` line.
