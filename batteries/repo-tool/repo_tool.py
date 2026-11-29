#!/usr/bin/env python3
"""repo_tool.py — GitHub repo push/pull workhorse for blastRadiusCiCd/blastRadius.

Wraps the /opt/hatch/bin/github connector CLI so no agent has to hand-operate
the connector. Built to the universal docking adapter contract
(agent-system-notes/UNIVERSAL-ADAPTER.md): uniform inputs (subcommands + JSON
manifest), uniform outputs (EVIDENCE:/ERROR: lines plus one final
"RESULT: {json}" line), uniform errors (typed statuses, distinct exit codes),
and explicit state (the snapshot sync record described below).

Snapshot pushes follow /opt/hatch/connectors/github/references/snapshot-push.md:
  * local files go through `github push-files` only (never call-tool with
    file contents, never a separate auth flow, never invented credentials);
  * a snapshot is UTF-8 text creates/updates only — no deletions, binaries,
    symlinks, file modes, tags, or local Git history;
  * at most 2,000 files and 16 MiB of UTF-8 content per snapshot;
  * sync provenance lives in the durable record adjacent to the staging dir:
        <canonical-stage-dir>.muse-github-snapshot-sync.json
    (never inside the staged tree; those basenames are excluded from pushes);
  * a confirmed-empty repository is initialized by the provider during the
    approved push (it may add a README.md and a separate initial commit);
  * for repositories with commits, each path is compared against its recorded
    sync base; divergence stops the push unless --allow-overwrite records
    explicit overwrite intent.

If a connector write requires approval, the connector's answer is surfaced as
status APPROVAL-REQUIRED — a result of the tool, not a failure of the tool.

Exit codes: 0 ok (incl. pull NOT-FOUND) · 3 approval required · 4 blocked /
divergence · 5 verification mismatch · 6 input error · 7 connector error.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

GITHUB_CLI = "/opt/hatch/bin/github"
DEFAULT_OWNER = "blastRadiusCiCd"
DEFAULT_REPO = "blastRadius"
MAX_FILES = 2000
MAX_BYTES = 16 * 1024 * 1024
MAX_PATHS_FILE = 1024 * 1024
SYNC_SUFFIX = ".muse-github-snapshot-sync.json"
EXCLUDED_BASENAMES = (SYNC_SUFFIX, SYNC_SUFFIX + ".tmp-")
SHA_RE = re.compile(r"\b[0-9a-f]{40}\b")

EXIT_OK = 0
EXIT_APPROVAL = 3
EXIT_BLOCKED = 4
EXIT_MISMATCH = 5
EXIT_INPUT = 6
EXIT_CONNECTOR = 7


# --------------------------------------------------------------------------
# Adapter surface: evidence / error / result emission
# --------------------------------------------------------------------------

class Reporter:
    def __init__(self, command):
        self.command = command
        self.evidence = []
        self.errors = []

    def ev(self, line):
        self.evidence.append(line)
        print(f"EVIDENCE: {line}", flush=True)

    def err(self, line):
        self.errors.append(line)
        print(f"ERROR: {line}", flush=True)

    def finish(self, status, exit_code, **extra):
        result = {
            "tool": "repo_tool",
            "command": self.command,
            "status": status,
            "evidence": self.evidence,
            "errors": self.errors,
        }
        result.update(extra)
        print("RESULT: " + json.dumps(result, sort_keys=True), flush=True)
        return exit_code


class ToolError(Exception):
    """Input/usage problem (exit 6)."""


class ConnectorError(Exception):
    """The connector CLI failed in a way that is not a clean remote answer."""


class ApprovalRequired(Exception):
    """A connector write is waiting on its own approval flow."""


# --------------------------------------------------------------------------
# Connector plumbing
# --------------------------------------------------------------------------

def run_cli(args, timeout=180):
    """Run the github CLI; return parsed stdout JSON (or None)."""
    try:
        proc = subprocess.run(
            [GITHUB_CLI] + args,
            capture_output=True, text=True, timeout=timeout,
        )
    except FileNotFoundError:
        raise ConnectorError(f"github CLI not found at {GITHUB_CLI}")
    except subprocess.TimeoutExpired:
        raise ConnectorError(f"github CLI timed out after {timeout}s: {' '.join(args[:3])}")
    out = (proc.stdout or "").strip()
    parsed = None
    if out:
        try:
            parsed = json.loads(out)
        except json.JSONDecodeError:
            parsed = None
    if proc.returncode != 0 and parsed is None:
        raise ConnectorError(
            f"github CLI exited {proc.returncode}: {(proc.stderr or out)[:400]}")
    return parsed, out


def approval_check(parsed, raw):
    """Detect a pending connector approval in a write result."""
    blob = raw.lower()
    if parsed and parsed.get("ok") is False:
        err_text = json.dumps(parsed).lower()
        if "approval" in err_text or "pending" in err_text:
            raise ApprovalRequired(json.dumps(parsed)[:400])
    if "approval_required" in blob or "pending approval" in blob:
        raise ApprovalRequired(raw[:400])


def call_read(name, arguments, timeout=120):
    parsed, _ = run_cli(
        ["call-read-tool", "--name", name, "--arguments-json", json.dumps(arguments)],
        timeout=timeout)
    if parsed is None or parsed.get("ok") is not True:
        raise ConnectorError(f"read tool {name} returned no ok result")
    return parsed.get("result") or {}


def content_texts(result):
    texts = []
    for item in result.get("content") or []:
        if item.get("type") == "text" and isinstance(item.get("text"), str):
            texts.append(item["text"])
    return texts


def result_is_error(result):
    return bool(result.get("isError"))


NOT_FOUND_MARKERS = ("not found", "404", "empty", "no such", "does not exist")


def extract_file_bytes(result):
    """Extract (found, data_bytes, blob_sha_or_None) from a get_file_contents result.

    Handles the shapes the MCP server returns: a JSON text item carrying
    content (+ optional base64 encoding / sha), or raw text content items.
    """
    if result_is_error(result):
        msg = " ".join(content_texts(result)).lower()
        if any(m in msg for m in NOT_FOUND_MARKERS):
            return (False, b"", None)
        raise ConnectorError("get_file_contents error: " + " ".join(content_texts(result))[:300])
    texts = content_texts(result)
    sha = None
    for t in texts:
        m = re.search(r'"sha"\s*:\s*"([0-9a-f]{40})"', t)
        if m:
            sha = m.group(1)
            break
    for t in texts:
        try:
            obj = json.loads(t)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(obj, dict) and isinstance(obj.get("content"), str):
            if obj.get("encoding") == "base64":
                import base64
                return (True, base64.b64decode(obj["content"]), obj.get("sha") or sha)
            return (True, obj["content"].encode("utf-8"), obj.get("sha") or sha)
    # Raw text: prefer text items that are not JSON metadata blobs.
    raw_items = []
    for t in texts:
        try:
            obj = json.loads(t)
            if isinstance(obj, (dict, list)):
                continue
        except (json.JSONDecodeError, ValueError):
            pass
        raw_items.append(t)
    if raw_items:
        return (True, "".join(raw_items).encode("utf-8"), sha)
    if texts:
        return (True, "".join(texts).encode("utf-8"), sha)
    return (False, b"", sha)


def git_blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def fetch_remote(owner, repo, path, ref=None):
    args = {"owner": owner, "repo": repo, "path": path}
    if ref:
        args["ref"] = ref
    return extract_file_bytes(call_read("get_file_contents", args))


def list_commits(owner, repo, sha=None, per_page=1):
    """Return list of commit dicts; [] for a confirmed-empty repository."""
    args = {"owner": owner, "repo": repo, "perPage": per_page,
            "fields": ["sha", "html_url"]}
    if sha:
        args["sha"] = sha
    result = call_read("list_commits", args)
    if result_is_error(result):
        msg = " ".join(content_texts(result)).lower()
        if "empty" in msg:
            return []
        raise ConnectorError("list_commits error: " + " ".join(content_texts(result))[:300])
    for t in content_texts(result):
        try:
            obj = json.loads(t)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict) and isinstance(obj.get("items"), list):
            return obj["items"]
    return []


def repo_is_empty(owner, repo):
    return len(list_commits(owner, repo, per_page=1)) == 0


def branch_head(owner, repo, branch):
    commits = list_commits(owner, repo, sha=branch, per_page=1)
    if not commits:
        return None
    return commits[0].get("sha")


# --------------------------------------------------------------------------
# Sync record (adapter state)
# --------------------------------------------------------------------------

def sync_record_path(stage_dir_canonical):
    return stage_dir_canonical + SYNC_SUFFIX


def load_sync_record(stage_dir_canonical):
    path = sync_record_path(stage_dir_canonical)
    if not os.path.exists(path):
        return [], path
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ToolError(f"sync record at {path} cannot be read/parsed ({e}); "
                        "stop and recover it — do not replace it")
    if not isinstance(data, list):
        raise ToolError(f"sync record at {path} is not a JSON array; stop and recover it")
    return data, path


def save_sync_record(path, entries):
    tmp = f"{path}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def sync_base_for(entries, owner, repo, branch, stage_dir_canonical, remote_path):
    base = None
    for e in entries:
        if (e.get("owner") == owner and e.get("repo") == repo
                and e.get("branch") == branch
                and e.get("source_dir") == stage_dir_canonical
                and remote_path in (e.get("paths") or [])):
            base = e.get("commit_sha")
    return base


def any_sync_history(entries, owner, repo, branch):
    return any(e.get("owner") == owner and e.get("repo") == repo
               and e.get("branch") == branch for e in entries)


# --------------------------------------------------------------------------
# status
# --------------------------------------------------------------------------

def cmd_status(rep, ns):
    parsed, _ = run_cli(["status"])
    if not parsed:
        raise ConnectorError("github status returned no JSON")
    rep.ev(f"connector auth_status={parsed.get('auth_status')} "
           f"authenticated={parsed.get('authenticated')}")
    tools = parsed.get("available_tools") or []
    rep.ev(f"push_files advertised: {'push_files' in tools}; "
           f"get_file_contents advertised: {'get_file_contents' in tools}")
    acct, _ = run_cli(["accounts"])
    accounts = (acct or {}).get("accounts") or []
    for a in accounts:
        rep.ev(f"account display_name={a.get('display_name')} default={a.get('is_default')} "
               f"needs_reauth={a.get('needs_reauth')}")
    result = call_read("search_repositories",
                       {"query": f"repo:{ns.owner}/{ns.repo}"})
    found = []
    for t in content_texts(result):
        try:
            obj = json.loads(t)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(obj, dict):
            found = obj.get("items") or []
    if not found:
        rep.ev(f"repo {ns.owner}/{ns.repo}: NOT VISIBLE through the connector")
        return rep.finish("REPO-NOT-VISIBLE", EXIT_BLOCKED,
                           owner=ns.owner, repo=ns.repo)
    item = found[0]
    rep.ev(f"repo {item.get('full_name')} private={item.get('private')} "
           f"default_branch={item.get('default_branch')} "
           f"created_at={item.get('created_at')} updated_at={item.get('updated_at')}")
    empty = repo_is_empty(ns.owner, ns.repo)
    rep.ev(f"repo {ns.owner}/{ns.repo} empty={empty} "
           f"(explicit empty-repository result from list_commits)" if empty else
           f"repo {ns.owner}/{ns.repo} empty=False")
    return rep.finish("OK", EXIT_OK, owner=ns.owner, repo=ns.repo, empty=empty)


# --------------------------------------------------------------------------
# pull
# --------------------------------------------------------------------------

def cmd_pull(rep, ns):
    found, data, sha = fetch_remote(ns.owner, ns.repo, ns.path, ref=ns.branch)
    if not found:
        rep.ev(f"pull {ns.owner}/{ns.repo}:{ns.path} -> NOT-FOUND "
               f"(repository empty or path absent; connector answered cleanly)")
        return rep.finish("NOT-FOUND", EXIT_OK, owner=ns.owner, repo=ns.repo,
                          path=ns.path)
    rep.ev(f"pull {ns.owner}/{ns.repo}:{ns.path} -> {len(data)} bytes "
           f"sha256={hashlib.sha256(data).hexdigest()}" +
           (f" blob_sha={sha}" if sha else ""))
    sys.stdout.write(data.decode("utf-8", errors="replace"))
    if data and not data.endswith(b"\n"):
        sys.stdout.write("\n")
    return rep.finish("OK", EXIT_OK, owner=ns.owner, repo=ns.repo, path=ns.path,
                      bytes=len(data))


# --------------------------------------------------------------------------
# push-manifest
# --------------------------------------------------------------------------

def load_manifest(ns):
    try:
        with open(ns.manifest, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except OSError as e:
        raise ToolError(f"manifest unreadable: {e}")
    except json.JSONDecodeError as e:
        raise ToolError(f"manifest is not valid JSON: {e}")
    files = doc
    branch = ns.branch
    message = ns.message
    if isinstance(doc, dict):
        files = doc.get("files")
        branch = branch or doc.get("branch")
        message = message or doc.get("message")
    if not isinstance(files, list) or not files:
        raise ToolError("manifest must be a non-empty list of {local, remote} pairs "
                        "(or an object with a 'files' list)")
    if not branch:
        raise ToolError("no branch named: pass --branch or set 'branch' in the manifest")
    return files, branch, message or f"repo_tool snapshot: {len(files)} file(s)"


def validate_remote_path(remote):
    if not isinstance(remote, str) or not remote:
        raise ToolError(f"remote path must be a non-empty string: {remote!r}")
    if remote.startswith("/") or remote.startswith("\\") or "\\" in remote:
        raise ToolError(f"remote path must be a clean relative path: {remote!r}")
    parts = remote.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ToolError(f"remote path has empty/dot segments: {remote!r}")
    base = parts[-1]
    # Guide: basenames *.muse-github-snapshot-sync.json and
    # *.muse-github-snapshot-sync.json.tmp-* are excluded at every depth.
    if base.endswith(SYNC_SUFFIX) or (SYNC_SUFFIX + ".tmp-") in base:
        raise ToolError(f"remote path names sync metadata (excluded at every depth): {remote!r}")
    return remote


def cmd_push_manifest(rep, ns):
    files, branch, message = load_manifest(ns)
    manifest_dir = os.path.dirname(os.path.abspath(ns.manifest))
    stage_dir = ns.stage_dir or os.path.join(manifest_dir, ".repo-tool-stage")
    stage_dir = os.path.realpath(stage_dir)
    entries_record, record_path = load_sync_record(stage_dir)
    rep.ev(f"staging dir (canonical): {stage_dir}")
    rep.ev(f"sync record: {record_path} ({len(entries_record)} prior entr"
           f"{'y' if len(entries_record) == 1 else 'ies'})")

    # ---- validate the declared set before anything is written -------------
    plan = []  # (local_abs, remote, data)
    seen_remote = set()
    total_bytes = 0
    for i, entry in enumerate(files):
        if not isinstance(entry, dict) or "local" not in entry or "remote" not in entry:
            raise ToolError(f"manifest entry {i} is not a {{local, remote}} pair: {entry!r}")
        local = entry["local"]
        remote = validate_remote_path(entry["remote"])
        if remote in seen_remote:
            raise ToolError(f"duplicate remote path in manifest: {remote}")
        seen_remote.add(remote)
        local_abs = local if os.path.isabs(local) else os.path.join(manifest_dir, local)
        local_abs = os.path.realpath(local_abs)
        if os.path.islink(local_abs) or not os.path.isfile(local_abs):
            raise ToolError(f"local file missing or a symlink: {local}")
        with open(local_abs, "rb") as f:
            data = f.read()
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            raise ToolError(f"local file is not UTF-8 (snapshots are text-only): {local}")
        total_bytes += len(data)
        plan.append((local_abs, remote, data))
    if len(plan) > MAX_FILES:
        raise ToolError(f"snapshot too large: {len(plan)} files > {MAX_FILES}")
    if total_bytes > MAX_BYTES:
        raise ToolError(f"snapshot too large: {total_bytes} bytes > {MAX_BYTES}")
    rep.ev(f"manifest validated: {len(plan)} file(s), {total_bytes} bytes of UTF-8")

    # ---- resolve repository / branch state --------------------------------
    empty = repo_is_empty(ns.owner, ns.repo)
    prior_history = any_sync_history(entries_record, ns.owner, ns.repo, branch)
    head = None
    if empty and not prior_history:
        rep.ev(f"target {ns.owner}/{ns.repo} is a confirmed-empty repository with no "
               f"prior sync history: no branch will be created and no head SHA is "
               f"required. NOTE: the provider may initialize the repository with a "
               f"README.md and a separate initial commit before the snapshot commit, "
               f"possibly on its default branch; a selected README.md replaces it.")
    elif empty and prior_history:
        raise ToolError("repository reads empty but prior sync history exists for this "
                        "target; missing remote state is divergence, not a first "
                        "upload — reconcile before pushing")
    else:
        head = branch_head(ns.owner, ns.repo, branch)
        if head is None:
            if not ns.create_branch:
                return rep.finish(
                    "BLOCKED", EXIT_BLOCKED, owner=ns.owner, repo=ns.repo,
                    branch=branch,
                    reason=f"branch {branch} does not exist; rerun with "
                           f"--create-branch (optionally --from-branch) to create it")
            call_args = {"owner": ns.owner, "repo": ns.repo, "branch": branch}
            if ns.from_branch:
                call_args["from_branch"] = ns.from_branch
            parsed, raw = run_cli(["call-tool", "--name", "create_branch",
                                   "--arguments-json", json.dumps(call_args)])
            approval_check(parsed, raw)
            if not parsed or parsed.get("ok") is not True:
                raise ConnectorError(f"create_branch failed: {raw[:300]}")
            rep.ev(f"branch {branch} created")
            head = branch_head(ns.owner, ns.repo, branch)
            if head is None:
                raise ConnectorError(f"branch {branch} created but head unreadable")
        rep.ev(f"branch {branch} head={head}")

        # ---- divergence check against recorded sync bases ------------------
        divergent = []
        for _local_abs, remote, data in plan:
            base = sync_base_for(entries_record, ns.owner, ns.repo, branch,
                                 stage_dir, remote)
            found_head, head_data, _ = fetch_remote(ns.owner, ns.repo, remote,
                                                    ref=branch)
            if base is None:
                if found_head and head_data != data:
                    divergent.append((remote, "present remotely with unknown sync "
                                              "base and different content"))
                continue
            found_base, base_data, _ = fetch_remote(ns.owner, ns.repo, remote,
                                                    ref=base)
            if found_head and not found_base:
                divergent.append((remote, "present at head but absent at sync base"))
            elif not found_head and found_base:
                divergent.append((remote, "deleted remotely since sync base"))
            elif found_head and head_data != base_data:
                divergent.append((remote, "remote content moved since sync base"))
            # remaining case: remote unchanged since base -> local edit is clean
        if divergent and not ns.allow_overwrite:
            for remote, why in divergent:
                rep.err(f"divergence: {remote}: {why}")
            return rep.finish("DIVERGED", EXIT_BLOCKED, owner=ns.owner,
                              repo=ns.repo, branch=branch,
                              divergent=[r for r, _ in divergent],
                              reason="rerun with --allow-overwrite to record "
                                     "explicit overwrite intent for these paths")
        if divergent:
            for remote, why in divergent:
                rep.ev(f"overwrite intent recorded for {remote}: {why}")

    # ---- stage -------------------------------------------------------------
    for _local_abs, remote, data in plan:
        dest = os.path.join(stage_dir, *remote.split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.islink(dest):
            raise ToolError(f"staged path is a symlink, refusing: {dest}")
        with open(dest, "wb") as f:
            f.write(data)
    paths_blob = b"".join(r.encode("utf-8") + b"\0" for _l, r, _d in plan)
    if len(paths_blob) > MAX_PATHS_FILE:
        raise ToolError("paths file would exceed 1 MiB")
    paths_file = stage_dir + ".paths-nul"
    with open(paths_file, "wb") as f:
        f.write(paths_blob)
    rep.ev(f"staged {len(plan)} file(s); paths file at {paths_file} "
           f"(NUL-delimited, outside the staged tree)")

    # ---- immediately before a first upload, recheck emptiness --------------
    if empty and not prior_history:
        if not repo_is_empty(ns.owner, ns.repo):
            return rep.finish("BLOCKED", EXIT_BLOCKED, owner=ns.owner, repo=ns.repo,
                              branch=branch,
                              reason="repository gained commits before the first "
                                     "upload; rerun so existing-repository checks apply")
        rep.ev("emptiness rechecked immediately before first upload: still empty")
    elif head is not None:
        now_head = branch_head(ns.owner, ns.repo, branch)
        if now_head != head:
            return rep.finish("BLOCKED", EXIT_BLOCKED, owner=ns.owner, repo=ns.repo,
                              branch=branch,
                              reason=f"branch head moved {head} -> {now_head}; "
                                     f"rerun so checks repeat against the new state")

    # ---- push ---------------------------------------------------------------
    parsed, raw = run_cli(
        ["push-files", "--owner", ns.owner, "--repo", ns.repo, "--branch", branch,
         "--message", message, "--source-dir", stage_dir,
         "--paths-file", paths_file],
        timeout=600)
    approval_check(parsed, raw)
    if not parsed or parsed.get("ok") is not True:
        raise ConnectorError(f"push_files failed: {raw[:400]}")
    rep.ev(f"push_files accepted for branch {branch}: {message!r}")
    sha_match = SHA_RE.search(raw)
    commit_sha = sha_match.group(0) if sha_match else None
    if commit_sha:
        rep.ev(f"provider-confirmed commit sha={commit_sha}")
    else:
        rep.ev("provider result carried no commit SHA; sync record will NOT be "
               "advanced (reconcile from the confirmed result before the next push)")

    # ---- read back and verify byte-equality ---------------------------------
    mismatches = []
    for _local_abs, remote, data in plan:
        found, remote_data, remote_sha = fetch_remote(ns.owner, ns.repo, remote,
                                                      ref=branch)
        if found and remote_data == data:
            rep.ev(f"VERIFY {remote}: MATCH ({len(data)} bytes, "
                   f"sha256={hashlib.sha256(data).hexdigest()[:16]}…)")
        elif not found and remote_sha and remote_sha == git_blob_sha(data):
            rep.ev(f"VERIFY {remote}: MATCH by blob sha ({remote_sha})")
        else:
            mismatches.append(remote)
            rep.err(f"VERIFY {remote}: MISMATCH (found={found}, "
                    f"remote_bytes={len(remote_data) if found else 0}, "
                    f"local_bytes={len(data)})")
    if empty and not prior_history:
        # Inspect what initialization left behind (guide: report extra files).
        try:
            root = call_read("get_file_contents",
                             {"owner": ns.owner, "repo": ns.repo, "path": "/",
                              "fields": ["name", "type"]})
            names = []
            for t in content_texts(root):
                try:
                    obj = json.loads(t)
                except (json.JSONDecodeError, ValueError):
                    continue
                if isinstance(obj, list):
                    names = [e.get("path") or e.get("name") for e in obj
                             if isinstance(e, dict)]
            extra = [n for n in names if n and n not in seen_remote]
            if extra:
                rep.ev(f"initialization left extra top-level entr"
                       f"{'y' if len(extra) == 1 else 'ies'} not in the snapshot: "
                       f"{', '.join(extra)}")
        except ConnectorError:
            rep.ev("post-initialization root listing unavailable; skipped")

    if mismatches:
        return rep.finish("VERIFY-MISMATCH", EXIT_MISMATCH, owner=ns.owner,
                          repo=ns.repo, branch=branch, commit_sha=commit_sha,
                          mismatches=mismatches)
    if commit_sha:
        entries_record.append({
            "owner": ns.owner, "repo": ns.repo, "branch": branch,
            "source_dir": stage_dir, "commit_sha": commit_sha,
            "paths": [r for _l, r, _d in plan],
        })
        save_sync_record(record_path, entries_record)
        rep.ev(f"sync record advanced: {record_path} now holds "
               f"{len(entries_record)} entr{'y' if len(entries_record) == 1 else 'ies'}")
    return rep.finish("OK", EXIT_OK, owner=ns.owner, repo=ns.repo, branch=branch,
                      commit_sha=commit_sha, files=len(plan),
                      verified=len(plan))


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="repo_tool",
        description="GitHub repo push/pull workhorse over the Muse connector CLI.")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--owner", default=DEFAULT_OWNER)
        sp.add_argument("--repo", default=DEFAULT_REPO)

    sp = sub.add_parser("status", help="connector status + account + repo visibility")
    common(sp)
    sp.set_defaults(fn=cmd_status)

    sp = sub.add_parser("pull", help="read a file from the repo and print it")
    common(sp)
    sp.add_argument("path", help="repository-relative file path")
    sp.add_argument("--branch", default=None, help="branch/ref to read at")
    sp.set_defaults(fn=cmd_pull)

    sp = sub.add_parser("push-manifest",
                        help="push a declared {local, remote} file set as one snapshot")
    common(sp)
    sp.add_argument("manifest", help="JSON manifest: a list of {local, remote} pairs "
                                     "(or {branch, message, files})")
    sp.add_argument("--branch", default=None)
    sp.add_argument("--message", default=None)
    sp.add_argument("--stage-dir", default=None,
                    help="persistent staging dir (default: <manifest-dir>/.repo-tool-stage)")
    sp.add_argument("--allow-overwrite", action="store_true",
                    help="record explicit overwrite intent for divergent paths")
    sp.add_argument("--create-branch", action="store_true",
                    help="create the target branch if the repo has commits but the branch is absent")
    sp.add_argument("--from-branch", default=None,
                    help="starting branch for --create-branch")
    sp.set_defaults(fn=cmd_push_manifest)
    return p


def main(argv=None):
    ns = build_parser().parse_args(argv)
    rep = Reporter(ns.command)
    try:
        return ns.fn(rep, ns)
    except ApprovalRequired as e:
        rep.err(f"connector write is pending its own approval flow: {e}")
        return rep.finish("APPROVAL-REQUIRED", EXIT_APPROVAL)
    except ToolError as e:
        rep.err(str(e))
        return rep.finish("INPUT-ERROR", EXIT_INPUT)
    except ConnectorError as e:
        rep.err(str(e))
        return rep.finish("CONNECTOR-ERROR", EXIT_CONNECTOR)


if __name__ == "__main__":
    sys.exit(main())
