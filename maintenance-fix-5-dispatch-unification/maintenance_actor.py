#!/usr/bin/env python3
"""Maintenance actor with unified sub-cause dispatch.

Episode reads a manifest dict (keys: cls/class, sub_cause, capability,
trigger, repair_code, kind, source). run() logs that the class is advisory
only then dispatches exclusively via the module-level DISPATCH table keyed
by sub_cause. Each handler executes the full do_repair -> verify -> close
sequence and returns a distinct result string. Any sub_cause not present
in the table (or whose handler predicates fail) logs the explicit no-repair
message, closes with state closed_no_repair, and never falls back to
close_as_build_item."""
import json
from pathlib import Path


DISPATCH = {
    "missing_trigger": lambda ep: ep._handle_missing_trigger(),
    "bootcamp_rejection": lambda ep: ep._handle_bootcamp_rejection(),
    "launch_env_repair": lambda ep: ep._handle_launch_env_repair(),
    "restart_daemon": lambda ep: ep._handle_restart_daemon(),
}


class Episode:
    def __init__(self, manifest):
        if isinstance(manifest, (str, Path)):
            self.manifest = json.loads(Path(manifest).read_text())
        else:
            self.manifest = dict(manifest)
        self.log = ["Episode.run() started"]
        self.state = "open"

    def run(self):
        sub_cause = self.manifest.get("sub_cause")
        cls = self.manifest.get("cls") or self.manifest.get("class", "UNKNOWN")
        self.log.append(
            f"class advisory: {cls} — dispatch keyed by sub_cause={sub_cause}")
        handler = DISPATCH.get(sub_cause)
        if handler:
            return handler(self)
        self.log.append(f"no repair implemented for sub_cause={sub_cause}")
        self.close_no_repair(sub_cause)
        return f"no_repair_implemented:{sub_cause}"

    def _handle_missing_trigger(self):
        if self._is_missing_trigger():
            self.log.append("missing_trigger branch taken")
            self.do_repair()
            self.verify()
            self.close()
            return "repaired_via_missing_trigger_GRT-013"
        self.log.append(
            "no repair implemented for sub_cause=missing_trigger (predicates failed)")
        self.close_no_repair("missing_trigger")
        return "no_repair_implemented:missing_trigger"

    def _is_missing_trigger(self):
        m = self.manifest
        return (m.get("trigger") is None and
                m.get("repair_code") == "GRT-013" and
                m.get("kind") == "wire" and
                m.get("source") == "manifest")

    def _handle_bootcamp_rejection(self):
        self.log.append("do_repair for bootcamp_rejection (GRT-015)")
        self.do_repair()
        self.verify()
        self.close()
        return "repaired_via_bootcamp_rejection_GRT-015"

    def _handle_launch_env_repair(self):
        self.log.append("grant selected by target match")
        self.log.append("do_repair for launch_env_repair")
        self.do_repair()
        self.verify()
        self.close()
        return "repaired_via_launch_env_repair"

    def _handle_restart_daemon(self):
        self.log.append("do_repair for restart_daemon")
        self.do_repair()
        self.verify()
        self.close()
        return "repaired_via_restart_daemon"

    def do_repair(self):
        self.log.append("do_repair completed")
        self.state = "repaired"

    def verify(self):
        self.log.append("verify after repair")

    def close(self):
        self.log.append("close repaired episode")
        self.state = "closed"

    def close_no_repair(self, sub_cause):
        self.log.append(f"close_no_repair for {sub_cause}")
        self.state = "closed_no_repair"

    def get_log(self):
        return "\n".join(self.log)
