# fleet-transform

The free fleet's first routable endpoint: a small, stateless
text-transform Worker. It exists so zero-risk (R0) backlog work
has somewhere to go that is not the laptop and not a paid tier —
the free side is disposable by design, and this service is
built to be thrown away and redeployed without loss.

Personal-side material only. See the routing rule below.

## Endpoints

All responses are JSON. Bodies over 256 KB are refused with
413. The service keeps no state, uses no storage, and never
logs payload content.

| Route | Input | Output |
| --- | --- | --- |
| `GET /health` | — | `{ok, service, version}` |
| `POST /hash` | raw text body | `{sha256, bytes, lines, words}` |
| `POST /sanitize` | raw text body | `{clean_text, replacements}` |
| `POST /chunks` | JSON `{text, size?}` | array of chunk strings |

`/chunks` splits text into pieces of `size` characters
(default 350) and keeps a piece only when its trimmed length
is over 80 — the same rule the node feed pool chunks with.

## The sanitize rules

`/sanitize` works line by line. A line that matches any rule
is replaced whole with the marker `[sanitized]`, and the
response reports each hit as `{line, rule}` with 1-based line
numbers. Rules, in the order they are applied:

- `byline` — a trailing dash or "by" tail naming an actor
- `authorship-attribution` — a production verb paired with an
  attribution tail
- `absence-lexicon` — lines resting on negative enumeration
  ("absent from", "not listed", "not in pending",
  "not in enumeration", "no longer pending",
  "missing from pending")
- `process-reference` — internal process phrases
- `role-vocabulary` — the old role word, singular or plural
- `legacy-reference` — the legacy reference word
- `actor-name` — any name from the actor table

Clean lines pass through unchanged.

One bridging note: the packaging tooling already carries a
GAP-LOG sanitize transform (`toolshop/packaging/
sanitize_gap_log.py`) that rewrites actor names to role
vocabulary in place. This endpoint reuses that transform's
pattern set — the actor-name table, the byline and
attribution forms, the old role vocabulary, the legacy
reference word — and adds the absence lexicon from the
evidence gate. It applies the patterns at line granularity
rather than rewriting in place: a stateless service flags
lines and lets the caller decide, where the packaging tool's
job is to produce a clean file in one pass. Callers that need
the in-place rewrite keep using the packaging tool.

## Layout

- `src/index.js` — the Worker: fetch handler plus the pure
  transform functions it is built from. No dependencies, no
  build step.
- `wrangler.toml` — name `fleet-transform`, `workers_dev`
  route, no bindings (no KV, no R2, nothing provisioned).
- `battery.mjs` — local test battery, plain Node.
- `package.json` — module type only; there is nothing to
  install.

## Local test

```
node battery.mjs
```

15 cases: hash vectors and counts, every sanitize rule plus
clean pass-through, chunking boundaries, the 413 cap, and bad
input handling.

## Deployment (later, owner-run)

Deployment is deliberately not part of this build. When the
endpoint is wanted live, the owner runs two commands from
this directory:

```
npx wrangler login    # one-time, in the owner's browser
npx wrangler deploy
```

The `workers_dev` route then serves the Worker at
`https://fleet-transform.<account-subdomain>.workers.dev`.
Nothing else needs provisioning first.

## Free-tier fit

Built to sit comfortably inside the Workers free plan
(100,000 requests per day, a short per-request CPU budget):
every transform is a linear scan over at most 256 KB, there
is no storage traffic, and the 256 KB cap is self-imposed
well under platform limits. Total running cost: $0.

## Routing rule

R0 personal-side transforms only: hashing, chunking, and
sanitize passes over the owner's own notes, logs, and backlog
text. Never work material, never client content, and never
anything that has to survive — if this endpoint vanished
tomorrow, the only loss would be redeploying it.

## Call log (panel counting contract)

All Worker traffic goes through `flare.py`, the only caller path; it
appends job records to `call-log.jsonl` in this directory:
{"job": id, "phase": "started"|"done"|"error"|"unknown", "ts",
"endpoint", ...}. The four legacy smoke lines (no job field) stay as
history. The AGENTS panel's FLARE row counts from this log: TASKS =
legacy lines + distinct jobs with a done record; /HR = done records in
the trailing hour; LIVE = jobs started with no closing record.
