#!/usr/bin/env python3
"""Maintenance actor with missing_trigger branch added to Episode.run().

The new branch is modeled on launch_env_repair (do_repair -> verify -> close)
and implements the battery-proven GRT-013 handler using four predicates
composed only from manifest evidence."""
import json
from pathlib import Path


class Episode:
    def __init__(self, manifest_path):
        self.manifest = json.loads(Path(manifest_path).read_text())
        self.log = ["Episode.run() started"]
        self.state = "open"

    def run(self):
        if (self.manifest.get("type") == "wire" and
                self.manifest.get("capability") is None):
            self.log.append("MISSING_CAPABILITY section entered")
            if self._is_missing_trigger():
                self.log.append("missing_trigger branch taken")
                self.do_repair()
                self.verify()
                self.close()
                return "repaired_via_missing_trigger_GRT-013"
            else:
                self.log.append("falling through to build-item close")
                self.close_as_build_item()
                return "closed_as_build_item"
        self.log.append("other case")
        self.close()
        return "closed_other"

    def _is_missing_trigger(self):
        # GRT-013: all four predicates composed from manifest evidence only
        return (self.manifest.get("trigger") is None and
                self.manifest.get("repair_code") == "GRT-013" and
                self.manifest.get("kind") == "wire" and
                self.manifest.get("source") == "manifest")

    def do_repair(self):
        self.log.append("do_repair for missing_trigger (GRT-013)")
        self.state = "repaired"

    def verify(self):
        self.log.append("verify after repair")

    def close(self):
        self.log.append("close repaired episode")
        self.state = "closed"

    def close_as_build_item(self):
        self.log.append("close as build-item")
        self.state = "closed_as_build_item"

    def get_log(self):
        return "\n".join(self.log)
