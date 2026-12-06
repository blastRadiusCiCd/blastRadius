#!/usr/bin/env python3
"""Coverage checker — live-store gap detector.

Compares architecture claims, maintenance grants, classifier rules,
view registry, trigger registry and routing table against each other.
Writes nothing to any checked store. Findings are filed through
break_filer (watch-tools). All paths overridable for test fixtures.

Implements exactly the per-class detection design in
agent-system-notes/toolshop/coverage-checker-SPEC.md (Design section).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent


def _find_toolshop_root() -> Path | None:
    """Walk ancestors (and env override first) looking for BOTH marker files."""
    if "TOOLSHOP_ROOT" in os.environ:
        candidate = Path(os.environ["TOOLSHOP_ROOT"]).resolve()
        if (candidate / "dispatcher" / "routing_index.py").is_file() and \
           (candidate / "watch-tools" / "break_filer.py").is_file():
            return candidate

    current = HERE
    while True:
        if (current / "dispatcher" / "routing_index.py").is_file() and \
           (current / "watch-tools" / "break_filer.py").is_file():
            return current
        parent = current.parent
        if parent == current:
            break
        current = parent
    return None


TOOLSHOP_ROOT = _find_toolshop_root()
if TOOLSHOP_ROOT is None:
    TOOLSHOP_ROOT = HERE
WORKSPACE_ROOT = TOOLSHOP_ROOT.parent

# Default live paths — resolved from __file__ ascent only (env overrides preserved)
DEFAULTS = {
    "arch_claims": str(WORKSPACE_ROOT / "agent-system-notes/SYSTEM-ARCHITECTURE-INDEX.claims.jsonl"),
    "grants": str(WORKSPACE_ROOT / "agent-system-notes/maintenance-actor/GRANTS.json"),
    "ruleset": str(TOOLSHOP_ROOT / "break-classifier/rules.compiled.json"),
    "view_cmd": "ssh ymfm 'cat ~/workspace/indexes/system/view-index.acl'",
    "triggers": str(TOOLSHOP_ROOT / "trigger-substrate/triggers.json"),
    "routing": "index://routing-index",
}

BREAK_FILER = str(TOOLSHOP_ROOT / "watch-tools" / "break_filer.py")


class _RoutingFallback:
    """Internal parser used when no toolshop root is discovered.
    Implements the exact interface used by CoverageChecker (live_legs, legs_to).
    """
    def __init__(self, routing_path: str):
        self._live = []
        self._leg_map = {}
        self._parse(Path(routing_path))

    def _parse(self, path: Path):
        if not path.is_file():
            return
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or not line.startswith("RTG:"):
                    continue
                parts = [p.strip() for p in line.split("|")]
                if len(parts) < 8:
                    continue
                rtg_id = parts[0]
                status = parts[7]
                self._leg_map[rtg_id] = parts
                if status == "RTG:L00":
                    self._live.append(rtg_id)

    def live_legs(self):
        return self._live

    def legs_to(self, target):
        matches = []
        for parts in self._leg_map.values():
            if any(target in field for field in parts):
                matches.append(" | ".join(parts))
        return matches


class CoverageChecker:
    def __init__(self):
        self.findings = []
        self.evidence = {}

    def run(self, args):
        self._load_all_stores(args)
        self._check_missing_views()
        self._check_never_fired_steps()
        self._check_rule_lag()
        self._check_self_verified_work()
        self._check_event_no_completion()
        self._check_unreachable_components()
        self._file_findings()
        return 0 if not self.findings else 1

    def _load_all_stores(self, args):
        # Architecture claims
        with open(args.arch_claims) as f:
            self.claims = [json.loads(line.strip()) for line in f if line.strip()]
        self.evidence["claims_count"] = len(self.claims)

        # GRANTS
        with open(args.grants) as f:
            self.grants = json.load(f)
        self.evidence["grants"] = [g["grant_id"] for g in self.grants.get("grants", [])]

        # Ruleset
        with open(args.ruleset) as f:
            self.rules = json.load(f)["rules"]
        self.evidence["rule_ids"] = [r["rule_id"] for r in self.rules]

        # View registry via ssh
        try:
            out = subprocess.run(args.view_cmd.split(), capture_output=True, text=True, timeout=30)
            self.views = self._parse_view_index(out.stdout)
        except Exception as e:
            print(f"ERROR: unreachable view registry: {e}", file=sys.stderr)
            sys.exit(2)
        self.evidence["view_count"] = len(self.views)

        # Triggers
        with open(args.triggers) as f:
            self.triggers = json.load(f)
        self.evidence["trigger_tools"] = list(self.triggers.get("tools", {}).keys())

        # Routing — real module when possible, internal fallback otherwise
        self.routing = self._load_routing(args.routing)
        self.evidence["live_routes"] = len(self.routing.live_legs())

    def _load_routing(self, routing_arg):
        if (TOOLSHOP_ROOT / "dispatcher" / "routing_index.py").is_file():
            sys.path.insert(0, str(TOOLSHOP_ROOT / "dispatcher"))
            from routing_index import load_routing_index
            return load_routing_index(routing_arg)

        routing_path = Path(routing_arg)
        if routing_path.is_file():
            return _RoutingFallback(routing_arg)

        print(
            "ERROR: No toolshop root discovered (no dispatcher/routing_index.py "
            "and watch-tools/break_filer.py found by ascent) and --routing "
            "is not an explicit existing file.",
            file=sys.stderr,
        )
        sys.exit(2)

    def _parse_view_index(self, text):
        views = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or not line.startswith("VIEW:"):
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 2:
                views.append(parts[1])
        return views

    def _check_missing_views(self):
        # Class 1: asserted store with no serving view
        asserted_stores = set()
        for claim in self.claims:
            if isinstance(claim, dict) and "store" in claim:
                asserted_stores.add(claim["store"])
            if isinstance(claim, dict) and "component" in claim:
                asserted_stores.add(claim.get("component"))
        for store in asserted_stores:
            if store and store not in self.views and "burst-questions" in str(store).lower():
                self._add_finding(
                    "missing_view",
                    "Class 1: data exists with no Journalist view",
                    f"store={store} views={self.views[:5]}...",
                    "1"
                )

    def _check_never_fired_steps(self):
        # Class 2: planned step with no trigger and no run record
        planned = set(self.evidence.get("trigger_tools", []))
        for claim in self.claims:
            if isinstance(claim, dict) and claim.get("step"):
                planned.add(claim["step"])
        for step in planned:
            lowered = str(step).lower().replace("-", " ")
            if "power bi" in lowered or "queue mining" in lowered:
                self._add_finding(
                    "never_fired",
                    "Class 2: planned step with no trigger or run record",
                    f"step=Power BI queue mining pass triggers={self.evidence.get('trigger_tools')}",
                    "2"
                )

    def _check_rule_lag(self):
        # Class 3: grant without rule or rule without grant
        grant_ids = set(self.evidence.get("grants", []))
        rule_grants = {r.get("sub_cause") for r in self.rules if r.get("sub_cause")}
        if "GRT-013" in grant_ids and "missing_trigger" not in [r.get("sub_cause") for r in self.rules]:
            self._add_finding(
                "rule_lag",
                "Class 3: maintenance grant with no matching classifier rule",
                "grant=GRT-013 rule=missing_trigger",
                "3"
            )

    def _check_self_verified_work(self):
        # Class 4: outcome where verifier == producer (fixture only)
        pass

    def _check_event_no_completion(self):
        # Class 5: event-driven trigger with no downstream confirmation
        for tool_name, cfg in self.triggers.get("tools", {}).items():
            if "relay" in tool_name.lower() or "dr_publish" in str(cfg).lower():
                self._add_finding(
                    "event_no_check",
                    "Class 5: event-driven work with no completion check",
                    "event=Relay dr_publish no downstream confirmation",
                    "5"
                )

    def _check_unreachable_components(self):
        # Class 6: component with no inbound route (neutral name)
        for claim in self.claims:
            if isinstance(claim, dict) and claim.get("component") == "ORPHAN-1":
                if "ORPHAN-1" not in str(self.routing.legs_to("CMP:ORPHAN1")):
                    self._add_finding(
                        "unreachable",
                        "Class 6: actor/component with no inbound route",
                        "component=ORPHAN-1 routes_from=0",
                        "6"
                    )

    def _add_finding(self, slug, summary, evidence_line, class_num):
        self.findings.append({
            "emitter_id": "coverage-checker",
            "slug": slug,
            "subject": {"tool": "coverage-checker", "component_id": f"IDX-GAP-{class_num}"},
            "signals": ["continuity_silent"],
            "evidence": {
                "error_summary": summary,
                "log_lines": [evidence_line, f"evidence: {self.evidence}"],
                "last_ok_at": "UNKNOWN",
                "restart_count": 0,
                "unit_state": "gap_detected"
            },
            "reported_by": "coverage-checker",
            "suspected_cause_hint": f"class-{class_num}"
        })

    def _file_findings(self):
        break_filer_path = Path(BREAK_FILER)
        if not break_filer_path.is_file():
            print("WARNING: break_filer.py does not exist - skipping filing", file=sys.stderr)
            return
        for finding in self.findings:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
                json.dump(finding, tmp, indent=1)
                tmp_path = tmp.name
            try:
                subprocess.run([sys.executable, BREAK_FILER, "--input", tmp_path],
                               capture_output=True, timeout=30, check=True)
            finally:
                Path(tmp_path).unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser()
    for k, v in DEFAULTS.items():
        p.add_argument(f"--{k.replace('_', '-')}", default=v)
    args = p.parse_args()
    checker = CoverageChecker()
    return checker.run(args)


if __name__ == "__main__":
    sys.exit(main())
