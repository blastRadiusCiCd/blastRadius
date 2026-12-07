#!/usr/bin/env python3
"""Battery tests for arch-index-gitops tool."""

import unittest
import tempfile
import json
from pathlib import Path
import sys

sys.path.insert(0, ".")

from main import load_declarative_sources, build_index, reconcile, detect_drift


class TestArchIndexGitOps(unittest.TestCase):
    def setUp(self):
        self.test_root = Path(tempfile.mkdtemp())
        self.sources = self.test_root / "declarative_sources"
        self.sources.mkdir(parents=True)
        self.golden = self.test_root / "golden"
        self.golden.mkdir()

        # Sample declarative claims
        claim1 = {
            "kind": "Capability",
            "subject": "auth-service",
            "level": "L3",
            "evidence": "https://example.com/evidence-1"
        }
        claim2 = {
            "kind": "Standard",
            "subject": "encryption-at-rest",
            "level": "L2",
            "evidence": "https://example.com/evidence-2"
        }

        with open(self.sources / "auth.claim.json", "w", encoding="utf-8") as f:
            json.dump(claim1, f, indent=2)
        with open(self.sources / "crypto.claim.json", "w", encoding="utf-8") as f:
            json.dump(claim2, f, indent=2)

        # Golden index for drift tests
        golden_index = build_index([claim1, claim2])
        with open(self.golden / "claim-index.json", "w", encoding="utf-8") as f:
            json.dump(golden_index, f, indent=2)

    def test_load_declarative_sources(self):
        claims = load_declarative_sources(self.sources)
        self.assertEqual(len(claims), 2)

    def test_build_index(self):
        claims = load_declarative_sources(self.sources)
        index = build_index(claims)
        self.assertIn("metadata", index)
        self.assertIn("claims", index)
        self.assertIn("fingerprint", index)
        self.assertEqual(len(index["claims"]), 2)
        self.assertIn("Capability:auth-service", index["claims"])
        self.assertIn("Standard:encryption-at-rest", index["claims"])

    def test_reconcile_produces_output(self):
        index = reconcile(str(self.sources), str(self.test_root / "output"))
        self.assertTrue((self.test_root / "output" / "claim-index.json").exists())
        self.assertTrue((self.test_root / "output" / "drift-report.txt").exists())
        self.assertIsNotNone(index.get("fingerprint"))

    def test_drift_detection_no_drift(self):
        index = reconcile(str(self.sources), str(self.test_root / "output"))
        result = detect_drift(index, str(self.golden / "claim-index.json"))
        self.assertEqual(result, "NO_DRIFT")

    def test_drift_detection_missing_golden(self):
        index = reconcile(str(self.sources), str(self.test_root / "output"))
        result = detect_drift(index, "/nonexistent/golden.json")
        self.assertEqual(result, "NO_GOLDEN_REFERENCE")


if __name__ == "__main__":
    test_names = [
        "load-declarative-sources",
        "build-index",
        "reconcile-produces-output",
        "drift-detection-no-drift",
        "drift-detection-missing-golden"
    ]
    method_names = [
        "test_load_declarative_sources",
        "test_build_index",
        "test_reconcile_produces_output",
        "test_drift_detection_no_drift",
        "test_drift_detection_missing_golden"
    ]

    failures = 0
    for case_name, method_name in zip(test_names, method_names):
        test_instance = TestArchIndexGitOps()
        test_instance.setUp()
        try:
            getattr(test_instance, method_name)()
            print(f"CASE {case_name} PASS must")
        except Exception:
            print(f"CASE {case_name} FAIL must")
            failures += 1
    if failures > 0:
        sys.exit(1)
