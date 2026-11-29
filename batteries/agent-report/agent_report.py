#!/usr/bin/env python3
"""Consolidated per-agent report — Imperatives Row 4 build.

One report per agent: name, threads running, capacity, used,
used %, available %, plus the full Sheet2 personas roster fields.
Built to Row 4 acceptance (state.json row 4, columns F/G):
every roster seat listed, figures reconcilable to source logs,
a stale or partial report FAILS LOUD instead of passing quietly.

Sources (all phone-side, read-only):
  roster      toolshop/imperatives-sync/registers-state.json (Sheet2)
  row4        toolshop/imperatives-sync/state.json (acceptance source)
  rex meter   agent-system-notes/rex-meter-log.md (owner-reported readings)
  grok ledger agent-system-notes/grok-seat/spend-ledger.tsv (per-call costs)
Existing component outputs are reused, not rebuilt: the Rex and
Grok figures here are parsed with the same rules as runway.py /
spend_join.py in agent-system-notes.

No value is invented: anything a source does not observe is
carried through as its explicit marker (UNMETERED, UNOBSERVED,
UNKNOWN, UNCAPPED) and percentages are computed only when both
used and capacity are numeric with capacity > 0.

Usage: python3 agent_report.py [--out-dir DIR]
       [--max-source-age-hours H] [--now ISO]
Exit: 0 = report written, all sources fresh and complete;
      2 = stale or partial source (report NOT written).
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CST = ZoneInfo("America/Chicago")
WORKSPACE = Path(__file__).resolve().parents[2]
SOURCES = {
    "roster": WORKSPACE / "toolshop/imperatives-sync/registers-state.json",
    "row4": WORKSPACE / "toolshop/imperatives-sync/state.json",
    "rex_meter": WORKSPACE / "agent-system-notes/rex-meter-log.md",
    "grok_ledger": WORKSPACE / "agent-system-notes/grok-seat/spend-ledger.tsv",
}
DEFAULT_OUT_DIR = WORKSPACE / "agent-system-notes/imperatives"
DEFAULT_MAX_SOURCE_AGE_HOURS = 168.0  # 7 days; tighten via flag for cadence runs
MARKERS = ("UNMETERED", "UNOBSERVED", "UNKNOWN", "UNCAPPED", "UNROUTED",
           "UNSCORED", "NONE")


class ReportError(Exception):
    """Stale, missing, or unparseable source — the report fails loud."""


def source_age_hours(path, now):
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return (now - mtime).total_seconds() / 3600.0


def check_sources(paths, now, max_age_hours):
    """Return provenance dict; raise ReportError on any problem."""
    prov = {}
    for key, path in paths.items():
        if not path.exists():
            raise ReportError(f"MISSING SOURCE: {key} at {path}")
        age = source_age_hours(path, now)
        if age > max_age_hours:
            raise ReportError(
                f"STALE SOURCE: {key} at {path} is {age:.1f}h old "
                f"(limit {max_age_hours}h)")
        prov[key] = {
            "path": str(path.relative_to(WORKSPACE)),
            "mtime_utc": datetime.fromtimestamp(
                path.stat().st_mtime, tz=timezone.utc).isoformat(),
            "age_hours": round(age, 2),
            "sha256_16": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
        }
    return prov


def parse_rex_meter(path):
    """Latest (timestamp_cst, spend_usd) plus reading count.

    Same row grammar as runway.py. A non-empty table row that does
    not parse is a loud failure, never a silent skip."""
    rows = []
    pat = re.compile(r"\| (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) \| "
                     r"\$(\d+(?:\.\d+)?) \|")
    for ln in path.read_text().splitlines():
        m = pat.match(ln)
        if m:
            rows.append((f"{m.group(1)} {m.group(2)}", float(m.group(3))))
        elif ln.startswith("| 20") and "Spend" not in ln:
            raise ReportError(f"UNPARSEABLE rex meter row: {ln!r}")
    if not rows:
        raise ReportError("rex meter log has no readings")
    return rows[-1], len(rows)


def parse_grok_ledger(path):
    """(total_usd, n_calls). Every cost cell must parse — a cell
    like '0.71 EST' contributes its numeric head; anything else
    fails loud (the 2026-11-28 silent-skip bug class)."""
    total, n = 0.0, 0
    with path.open(newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            raw = (r.get("cost_usd") or "").strip()
            try:
                total += float(raw.split()[0])
            except (ValueError, IndexError):
                raise ReportError(f"UNPARSEABLE grok ledger cost: {raw!r}")
            n += 1
    if n == 0:
        raise ReportError("grok ledger has no calls")
    return round(total, 4), n


def resolve(value, subs):
    if isinstance(value, str):
        for k, v in subs.items():
            value = value.replace("{" + k + "}", v)
        return value
    return value


def pct(used, capacity):
    """(used_pct, available_pct) or (marker, marker). Percentages
    exist only when both inputs are numeric and capacity > 0."""
    if isinstance(used, (int, float)) and isinstance(capacity, (int, float)):
        if capacity > 0:
            u = round(used / capacity * 100, 1)
            return u, round(100 - u, 1)
        return "UNKNOWN", "UNKNOWN"  # zero capacity: no meaningful %
    if isinstance(used, str) and used in MARKERS:
        return used, used
    return "UNKNOWN", "UNKNOWN"


def build_report(now=None, max_age_hours=DEFAULT_MAX_SOURCE_AGE_HOURS,
                 sources=None):
    now = now or datetime.now(timezone.utc)
    sources = sources or SOURCES
    prov = check_sources(sources, now, max_age_hours)

    roster_doc = json.loads(sources["roster"].read_text())
    headers = roster_doc["sheet2"]["headers"]
    rows = roster_doc["sheet2"]["rows"]
    row4 = json.loads(sources["row4"].read_text())["rows"]["4"]
    (rex_when, rex_spend), rex_n = parse_rex_meter(sources["rex_meter"])
    grok_total, grok_n = parse_grok_ledger(sources["grok_ledger"])
    subs = {"rex_spend": f"{rex_spend:.2f}", "rex_when": rex_when,
            "grok_total": f"{grok_total:.4f}"}

    agents = []
    for row in rows:
        rec = {h: resolve(v, subs) for h, v in zip(headers, row)}
        # Rex/Grok 'used capacity' cells carry the same placeholders
        # the live probes resolve; coerce resolved numerics back.
        for key in ("capacity", "used capacity", "ceiling amount",
                    "spend to date"):
            v = rec.get(key)
            if isinstance(v, str):
                try:
                    rec[key] = float(v) if "." in v else int(v)
                except ValueError:
                    pass
        used_pct, avail_pct = pct(rec["used capacity"], rec["capacity"])
        figure_sources = {
            "capacity/used (roster)": prov["roster"]["path"],
            "used % / available %": "computed here: used/capacity*100",
        }
        name = rec["agent name"]
        if name == "Rex":
            figure_sources["used/spend"] = (
                f"{prov['rex_meter']['path']} latest reading "
                f"{rex_when} CST (${rex_spend:.2f} of {rex_n} readings)")
        elif name == "Grok":
            figure_sources["used/spend"] = (
                f"{prov['grok_ledger']['path']} sum of {grok_n} calls "
                f"= ${grok_total:.4f}")
        agents.append({
            "name": name,
            "role": rec["role / function"],
            "seat_type": rec["seat type"],
            "provider": rec["provider"],
            "status": rec["status"],
            "status_as_of": rec["status as-of"],
            "period": rec["period"],
            "capacity_unit": rec["capacity unit"],
            "capacity": rec["capacity"],
            "used": rec["used capacity"],
            "used_pct": used_pct,
            "available_pct": avail_pct,
            "threads_running": rec["threads running"],
            "cost_model": rec["cost model"],
            "ceiling_amount": rec["ceiling amount"],
            "ceiling_status": rec["ceiling status"],
            "spend_to_date": rec["spend to date"],
            "meter_source": rec["meter source"],
            "primary_work_classes": rec["primary work classes"],
            "charter_limits": rec["charter limits"],
            "covers": rec["covers"],
            "covered_by": rec["covered by"],
            "rate_limits_caps": rec["rate limits / caps"],
            "last_verified_activity": rec["last verified activity"],
            "reset_refresh_schedule": rec["reset / refresh schedule"],
            "value_score": rec["value score"],
            "find_score": rec["find score"],
            "evidence_source": rec["evidence source"],
            "figure_sources": figure_sources,
        })

    return {
        "report": "Consolidated per-agent report (Imperatives Row 4)",
        "generated_at_cst": now.astimezone(CST).strftime("%Y-%m-%d %H:%M CST"),
        "acceptance_source": "toolshop/imperatives-sync/state.json row 4 "
                             "columns F/G",
        "acceptance_F": row4["F"],
        "definition_of_done_G": row4["G"],
        "seat_count": len(agents),
        "live_probe_resolutions": {
            "rex_spend_usd": rex_spend, "rex_reading_at_cst": rex_when,
            "rex_readings_total": rex_n,
            "grok_total_usd": grok_total, "grok_calls_total": grok_n,
        },
        "sources": prov,
        "agents": agents,
        "named_gaps": [
            "threads_running is UNOBSERVED for every seat — no source "
            "counts live threads; carried as the roster marker, not 0.",
            "Phoenix used (31 of 100 PCT_WEEKLY) is the roster's "
            "2026-11-28 13:25 CST subscription readout; no live probe "
            "for it exists phone-side, so it ages with the roster.",
            "Seats with UNCAPPED/UNMETERED/UNKNOWN capacity carry no "
            "percentage by design — a % would be fabricated.",
            "Cadence (30-min + on state change) is an invoke contract "
            "for a scheduler to call; this tool deliberately does not "
            "register or edit any schedule itself.",
        ],
    }


def render_md(rep):
    lines = [
        "# Consolidated Agent Report — Imperatives Row 4",
        "",
        f"Generated: {rep['generated_at_cst']} · Seats: {rep['seat_count']}"
        " · Every figure cites its source; unobserved values are "
        "marked, never invented.",
        "",
        "## Headline (live-probed)",
        "",
        f"- Rex: ${rep['live_probe_resolutions']['rex_spend_usd']:.2f} "
        f"spent (latest reading "
        f"{rep['live_probe_resolutions']['rex_reading_at_cst']} CST, "
        f"{rep['live_probe_resolutions']['rex_readings_total']} readings "
        "in rex-meter-log.md)",
        f"- Grok: ${rep['live_probe_resolutions']['grok_total_usd']:.2f} "
        f"cumulative over "
        f"{rep['live_probe_resolutions']['grok_calls_total']} ledgered "
        "calls (spend-ledger.tsv)",
        "",
        "## Per-agent",
        "",
        "| Agent | Status | Threads | Capacity | Used | Used % | "
        "Available % | Spend to date |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for a in rep["agents"]:
        def f(v):
            return f"{v:g}" if isinstance(v, (int, float)) else str(v)
        cap = f"{f(a['capacity'])} {a['capacity_unit']}"
        lines.append(
            f"| {a['name']} | {a['status']} | {a['threads_running']} "
            f"| {cap} | {f(a['used'])} | {f(a['used_pct'])} "
            f"| {f(a['available_pct'])} | {f(a['spend_to_date'])} |")
    lines += ["", "## Full roster fields (per agent)", ""]
    for a in rep["agents"]:
        lines.append(f"### {a['name']}")
        for k, v in a.items():
            if k in ("name", "figure_sources"):
                continue
            lines.append(f"- {k}: {v}")
        lines.append("- figure_sources: " + "; ".join(
            f"{k} <- {v}" for k, v in a["figure_sources"].items()))
        lines.append("")
    lines += ["## Sources", ""]
    for k, v in rep["sources"].items():
        lines.append(f"- {k}: {v['path']} (mtime {v['mtime_utc']}, "
                     f"age {v['age_hours']}h, sha256[:16] {v['sha256_16']})")
    lines += ["", "## Named gaps", ""]
    lines += [f"- {g}" for g in rep["named_gaps"]]
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--max-source-age-hours", type=float,
                    default=DEFAULT_MAX_SOURCE_AGE_HOURS)
    args = ap.parse_args(argv)
    try:
        rep = build_report(max_age_hours=args.max_source_age_hours)
    except ReportError as e:
        print(f"AGENT REPORT FAILED: {e}", file=sys.stderr)
        return 2
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "AGENT-REPORT.json").write_text(json.dumps(rep, indent=1) + "\n")
    (out / "AGENT-REPORT.md").write_text(render_md(rep))
    print(f"OK seats={rep['seat_count']} "
          f"rex=${rep['live_probe_resolutions']['rex_spend_usd']:.2f} "
          f"grok=${rep['live_probe_resolutions']['grok_total_usd']:.4f} "
          f"-> {out}/AGENT-REPORT.md + .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
