#!/usr/bin/env python3
"""Battery test exercising real behaviour of repscan-util-registry-drift-flag."""

import unittest
from entry import detect_registry_drift


class TestRepscanUtilRegistryDriftFlag(unittest.TestCase):

    def test_util_registry_drift_flag(self):
        utilization = [
            {"kind": "utilization-activity", "subject": "util-registry-drift-flag"}
        ]
        registry = {"tools": ["toolA", "toolB"]}

        events = detect_registry_drift(utilization, registry)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "util_registry_drift_flag")
        self.assertEqual(events[0]["fingerprint"], "87e847620049cc55")
        self.assertEqual(events[0]["severity"], "medium")
        self.assertIn("handled_by", events[0])

    def test_unregistered_utilization(self):
        utilization = [
            {"kind": "utilization-activity", "subject": "unknown-tool"}
        ]
        registry = {"tools": ["toolA", "toolB"]}

        events = detect_registry_drift(utilization, registry)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "unregistered_utilization")
        self.assertEqual(events[0]["subject"], "unknown-tool")

    def test_no_drift(self):
        utilization = [
            {"kind": "utilization-activity", "subject": "toolA"}
        ]
        registry = {"tools": ["toolA", "toolB"]}

        events = detect_registry_drift(utilization, registry)
        self.assertEqual(len(events), 0)

    def test_mixed_events(self):
        utilization = [
            {"kind": "utilization-activity", "subject": "util-registry-drift-flag"},
            {"kind": "utilization-activity", "subject": "toolA"},
            {"kind": "utilization-activity", "subject": "unknown-tool"}
        ]
        registry = {"tools": ["toolA", "toolB"]}

        events = detect_registry_drift(utilization, registry)
        self.assertEqual(len(events), 2)
        types = {e["type"] for e in events}
        self.assertIn("util_registry_drift_flag", types)
        self.assertIn("unregistered_utilization", types)




def _run_one(_method):
    import unittest as _ut
    _suite = _ut.TestSuite()
    _suite.addTest(TestRepscanUtilRegistryDriftFlag(_method))
    _res = _ut.TextTestRunner(verbosity=1).run(_suite)
    assert _res.wasSuccessful(), f"unittest {_method} failed"


# --- CASE protocol runner (converted 2026-12-05, bootcamp backfill round 2) ---
import sys as _sys

_CASES = [
    ("util-registry-drift-flag", lambda: _run_one("test_util_registry_drift_flag")),
    ("unregistered-utilization", lambda: _run_one("test_unregistered_utilization")),
    ("no-drift", lambda: _run_one("test_no_drift")),
    ("mixed-events", lambda: _run_one("test_mixed_events")),
]

if __name__ == "__main__":
    _failed = 0
    for _name, _fn in _CASES:
        try:
            _fn()
        except SystemExit as _e:
            if _e.code not in (0, None):
                _failed += 1
                print(f"CASE {_name} FAIL must")
                print(f"  SystemExit: {_e.code}")
            else:
                print(f"CASE {_name} PASS must")
        except Exception as _e:
            _failed += 1
            print(f"CASE {_name} FAIL must")
            print(f"  {type(_e).__name__}: {_e}")
        else:
            print(f"CASE {_name} PASS must")
    _sys.exit(1 if _failed else 0)
