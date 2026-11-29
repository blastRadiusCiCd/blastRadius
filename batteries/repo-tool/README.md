# repo_tool — GitHub repo push/pull workhorse

`repo_tool.py` (Python stdlib only) wraps the Muse GitHub connector CLI
(`/opt/hatch/bin/github`) for the repo **blastRadiusCiCd/blastRadius**, so no
agent has to hand-operate the connector. It never invents credentials and
never bypasses the connector's own approval flow: if a write needs approval,
the tool reports status `APPROVAL-REQUIRED` (exit 3) as its result.

Built to the universal docking adapter contract: every subcommand prints
`EVIDENCE:` lines as it works, `ERROR:` lines for problems, and one final
machine-readable `RESULT: {json}` line. Durable state is the snapshot sync
record (below).

## Subcommands

```text
repo_tool.py status [--owner O] [--repo R]
    Connector auth status, linked account, whether push_files /
    get_file_contents are advertised, repo visibility, and whether the
    repo is empty (proven by the explicit empty-repository result).

repo_tool.py pull <path> [--branch B] [--owner O] [--repo R]
    Reads one file via get_file_contents and prints it. A missing path or
    an empty repo is a clean NOT-FOUND result (exit 0), not an error.

repo_tool.py push-manifest <manifest.json> --branch <branch>
             [--message M] [--stage-dir D] [--allow-overwrite]
             [--create-branch [--from-branch B]] [--owner O] [--repo R]
    Pushes the declared file set as ONE snapshot commit via the connector's
    `github push-files`, then reads every file back and prints a VERIFY
    line per file (byte-equality against the local copy). On confirmed
    success it appends the commit SHA and exact submitted paths to the
    sync record.
```

Exit codes: 0 ok · 3 approval required · 4 blocked/divergence ·
5 verification mismatch · 6 input error · 7 connector error.

## Manifest format

A JSON list of `{local, remote}` pairs. `local` paths resolve relative to
the manifest's own directory; `remote` is the clean repository-relative
path the file lands at:

```json
[
  {"local": "README.md",            "remote": "README.md"},
  {"local": "src/toolshop/x.py",    "remote": "toolshop/x.py"}
]
```

An object form is also accepted — `{"branch": "main", "message": "...",
"files": [ ...pairs... ]}` — with `--branch` / `--message` taking
precedence. One manifest per mirrored tree: files are staged into a
persistent staging dir (default `<manifest-dir>/.repo-tool-stage`), and the
sync record lives beside it at
`<stage-dir>.muse-github-snapshot-sync.json`.

## Limits (from the connector's snapshot-push guide)

- Snapshots are **UTF-8 text creates/updates only**: no deletions, no
  binary files, no symlinks, no file modes, no tags, no local Git history.
  At most **2,000 files** and **16 MiB** of content per push. A file a
  later manifest omits simply stays in the repo.
- Sync-metadata basenames (`*.muse-github-snapshot-sync.json`,
  `*.muse-github-snapshot-sync.json.tmp-*`) are excluded at every depth
  and rejected if declared.
- First push to the empty repo lets the provider initialize it — it may
  add its own `README.md` and a separate initial commit first; the tool
  reports any extra files it finds afterward.
- Once the repo has commits, each path is compared with its recorded sync
  base. Divergence (remote moved, deleted, or present with unknown base)
  stops the push; `--allow-overwrite` is the explicit overwrite intent.
  The CLI offers no atomic head precondition, so the tool re-checks the
  branch head immediately before pushing.
