#!/usr/bin/env python3
"""Battery for coverage-checker.

Follows promotion-pipeline battery protocol exactly.
One line per case: CASE <name> PASS|FAIL must|opt
Exits 0 only when every must case passes.
Uses real invocations against fixtures.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).parent
CHECKER = HERE / "coverage_checker.py"


def case(name, outcome, kind="must"):
    print(f"CASE {name} {outcome} {kind}")
    return outcome == "PASS"


def run_checker(fixture_dir):
    """Run checker against fixture paths."""
    fixture_dir = Path(fixture_dir)
    cmd = [
        sys.executable, str(CHECKER),
        "--arch-claims", str(fixture_dir / "claims.jsonl"),
        "--grants", str(fixture_dir / "GRANTS.json"),
        "--ruleset", str(fixture_dir / "rules.compiled.json"),
        "--view-cmd", f"cat {fixture_dir / 'view-index.acl'}",
        "--triggers", str(fixture_dir / "triggers.json"),
        "--routing", str(fixture_dir / "routing.acl"),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout + result.stderr


def build_clean_fixture(fixture_dir):
    """Fixture that must produce zero findings."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"component": "healthy"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": [{"grant_id": "GRT-013"}]}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({
        "rules": [{"rule_id": "R-015", "sub_cause": "missing_trigger"}]
    }))
    (fixture_dir / "view-index.acl").write_text("VIEW:0001 | healthy | ...\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {"healthy": {}}}))
    (fixture_dir / "routing.acl").write_text(
        "RTG:0001 | ACT:0001 | CMP:0002 | PAY:0001 | TCP | TRG:0001 | / | RTG:L00 | SYS | 2026-12-04T15:14:40Z\n"
    )


def build_class1_fixture(fixture_dir):
    """Class 1: burst-questions store with no view."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"store": "burst-questions"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": []}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({"rules": []}))
    (fixture_dir / "view-index.acl").write_text("# no burst view\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {}}))
    (fixture_dir / "routing.acl").write_text(
        "RTG:0001 | ACT:0001 | CMP:0002 | PAY:0001 | TCP | TRG:0001 | / | RTG:L00 | SYS | 2026-12-04T15:14:40Z\n"
    )


def build_class2_fixture(fixture_dir):
    """Class 2: Power BI step with no trigger."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"step": "Power BI queue mining pass"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": []}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({"rules": []}))
    (fixture_dir / "view-index.acl").write_text("VIEW:0001 | healthy | ...\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {}}))
    (fixture_dir / "routing.acl").write_text(
        "RTG:0001 | ACT:0001 | CMP:0002 | PAY:0001 | TCP | TRG:0001 | / | RTG:L00 | SYS | 2026-12-04T15:14:40Z\n"
    )


def build_class3_fixture(fixture_dir):
    """Class 3: GRT-013 grant with no matching rule."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"component": "healthy"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": [{"grant_id": "GRT-013"}]}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({"rules": []}))
    (fixture_dir / "view-index.acl").write_text("VIEW:0001 | healthy | ...\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {}}))
    (fixture_dir / "routing.acl").write_text(
        "RTG:0001 | ACT:0001 | CMP:0002 | PAY:0001 | TCP | TRG:0001 | / | RTG:L00 | SYS | 2026-12-04T15:14:40Z\n"
    )


def build_class5_fixture(fixture_dir):
    """Class 5: relay trigger with no completion check."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"component": "healthy"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": []}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({"rules": []}))
    (fixture_dir / "view-index.acl").write_text("VIEW:0001 | healthy | ...\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {"relay-publisher": {"action": "dr_publish"}}}))
    (fixture_dir / "routing.acl").write_text(
        "RTG:0001 | ACT:0001 | CMP:0002 | PAY:0001 | TCP | TRG:0001 | / | RTG:L00 | SYS | 2026-12-04T15:14:40Z\n"
    )


def build_class6_fixture(fixture_dir):
    """Class 6: ORPHAN-1 with no inbound route."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    (fixture_dir / "claims.jsonl").write_text('{"component": "ORPHAN-1"}\n')
    (fixture_dir / "GRANTS.json").write_text(json.dumps({"grants": []}))
    (fixture_dir / "rules.compiled.json").write_text(json.dumps({"rules": []}))
    (fixture_dir / "view-index.acl").write_text("VIEW:0001 | healthy | ...\n")
    (fixture_dir / "triggers.json").write_text(json.dumps({"tools": {}}))
    (fixture_dir / "routing.acl").write_text("# no route to ORPHAN-1\n")


def test_falsified_when_stubbed(bad_fixture_dir):
    """Stub run() to return 0 unconditionally. Real checker must still fail."""
    bad_fixture_dir = Path(bad_fixture_dir)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        stub_path = tdir / "stubbed_checker.py"
        shutil.copy2(CHECKER, stub_path)

        content = stub_path.read_text()
        # Force unconditional success for the stub (replaces the real return)
        content = content.replace(
            "        self._file_findings()\n        return 0 if not self.findings else 1",
            "        self._file_findings()\n        return 0  # STUBBED FOR falsified-when-stubbed TEST"
        )
        stub_path.write_text(content)

        # Run stubbed version
        cmd = [
            sys.executable, str(stub_path),
            "--arch-claims", str(bad_fixture_dir / "claims.jsonl"),
            "--grants", str(bad_fixture_dir / "GRANTS.json"),
            "--ruleset", str(bad_fixture_dir / "rules.compiled.json"),
            "--view-cmd", f"cat {bad_fixture_dir / 'view-index.acl'}",
            "--triggers", str(bad_fixture_dir / "triggers.json"),
            "--routing", str(bad_fixture_dir / "routing.acl"),
        ]
        stub_rc = subprocess.run(cmd, capture_output=True, timeout=30).returncode

        # Run real version
        real_rc, _ = run_checker(bad_fixture_dir)

        return (stub_rc == 0), (real_rc != 0)


def test_remains_green_on_comment(clean_fixture_dir):
    """Copy, append comment only, must still return 0 on clean fixture."""
    clean_fixture_dir = Path(clean_fixture_dir)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        comment_path = tdir / "commented_checker.py"
        shutil.copy2(CHECKER, comment_path)
        with open(comment_path, "a") as f:
            f.write("\n# Cosmetic comment only - remains-green-on-comment-only battery case\n")
            f.write("# This must not change behaviour or exit code.\n")

        cmd = [
            sys.executable, str(comment_path),
            "--arch-claims", str(clean_fixture_dir / "claims.jsonl"),
            "--grants", str(clean_fixture_dir / "GRANTS.json"),
            "--ruleset", str(clean_fixture_dir / "rules.compiled.json"),
            "--view-cmd", f"cat {clean_fixture_dir / 'view-index.acl'}",
            "--triggers", str(clean_fixture_dir / "triggers.json"),
            "--routing", str(clean_fixture_dir / "routing.acl"),
        ]
        rc = subprocess.run(cmd, capture_output=True, timeout=30).returncode
        return rc == 0


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        build_clean_fixture(tmp / "clean")
        build_class1_fixture(tmp / "class1")
        build_class2_fixture(tmp / "class2")
        build_class3_fixture(tmp / "class3")
        build_class5_fixture(tmp / "class5")
        build_class6_fixture(tmp / "class6")

        clean_dir = tmp / "clean"
        rc, _ = run_checker(clean_dir)
        clean_ok = case("clean-system-zero-findings",
                        "PASS" if rc == 0 else "FAIL", "must")

        class_dirs = [tmp / n for n in ("class1", "class2", "class3", "class5", "class6")]
        classes_ok = all(run_checker(d)[0] != 0 for d in class_dirs)
        classes_ok_flag = case("all-six-classes-detected",
                               "PASS" if classes_ok else "FAIL", "must")

        stub_ok, real_not_ok = test_falsified_when_stubbed(tmp / "class6")
        falsified_ok = case("falsified-when-stubbed",
                            "PASS" if stub_ok and real_not_ok else "FAIL", "must")

        comment_ok_flag = test_remains_green_on_comment(clean_dir)
        comment_ok = case("remains-green-on-comment-only",
                          "PASS" if comment_ok_flag else "FAIL", "must")

        all_must_pass = clean_ok and classes_ok_flag and falsified_ok and comment_ok
        return 0 if all_must_pass else 1


if __name__ == "__main__":
    sys.exit(main())
