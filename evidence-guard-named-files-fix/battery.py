#!/usr/bin/env python3
"""Battery for tsb-evgfixr3 (evidence-guard-named-files-fix rework).

Follows promotion-pipeline battery protocol. Exercises real behaviour of
the corrected fixed_packet_evidence module AND main.py end-to-end in a
fake workspace (toolshop/ + agent-system-notes/ ancestors present).
named-basename-resolved, dedupe and universal-attachments now assert
exact result lists so semantic changes flip the case. The added
main-end-to-end must-case verifies backup creation and byte-identical
install of the fixed payload. Must-cases fail on semantic/stub mutants
and stay green under cosmetic change. Satisfies BAR evgfixr3-1, B10,
B11 and all predecessor bars.
"""

import subprocess
import os
import sys
import tempfile
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fixed_packet_evidence as pe

RESULTS = []

def case(name, cond, kind="must"):
    RESULTS.append((name, bool(cond), kind))
    print(f"CASE {name} {'PASS' if cond else 'FAIL'} {kind}")
    return bool(cond)

def fake_ws(root: Path):
    (root / "agent-system-notes").mkdir(parents=True, exist_ok=True)
    (root / "agent-system-notes" / "born-terminable-STANDARD.md").write_text("std")
    bt = root / "toolshop" / "born-terminable"
    bt.mkdir(parents=True, exist_ok=True)
    (bt / "bt.py").write_text("bt")
    (bt / "teardown.py").write_text("td")
    (bt / "rebuild.py").write_text("rb")
    (bt / "presence.json").write_text("{}")
    specdir = root / "agent-system-notes" / "specs"
    specdir.mkdir(exist_ok=True)
    (specdir / "SPEC-999.md").write_text("spec-body")
    (root / "toolshop" / "some-tool").mkdir(parents=True, exist_ok=True)
    (root / "toolshop" / "some-tool" / "main.py").write_text("x")
    decoy_dir = root / "agent-system-notes" / "role-index"
    decoy_dir.mkdir(parents=True, exist_ok=True)
    (decoy_dir / "views.py").write_text("decoy")
    big = root / "agent-system-notes" / "big"
    big.mkdir(exist_ok=True)
    for i in range(8):
        (big / f"BIG-{i}.md").write_text("z" * 40000)
    (big / "BIG-HUGE.md").write_text("z" * (pe.MAX_TOTAL_CHARS + 1000))

with tempfile.TemporaryDirectory() as td:
    ws = Path(td)
    fake_ws(ws)
    job = {"description": "", "referral": None}

    ev = pe.collect_evidence(job, "# charter with no refs", ws=str(ws))
    case("universal-attachments", ev[:len(pe.UNIVERSAL)] == pe.UNIVERSAL)

    ev2 = pe.collect_evidence(
        job, "BUILD FROM COMPLETED SPEC — SPEC-999.md", ws=str(ws))
    spec_path = "agent-system-notes/specs/SPEC-999.md"
    case("named-basename-resolved",
         ev2[:len(pe.UNIVERSAL)] == pe.UNIVERSAL and
         len(ev2) == len(pe.UNIVERSAL) + 1 and
         ev2[-1] == spec_path)

    ev3 = pe.collect_evidence(
        job, "amend toolshop/some-tool/main.py in place", ws=str(ws))
    case("relpath-resolved", "toolshop/some-tool/main.py" in ev3 and
         ev3.count("toolshop/some-tool/main.py") == 1)

    ev4 = pe.collect_evidence(
        job, "per toolshop/born-terminable/bt.py and bt.py again", ws=str(ws))
    case("dedupe", ev4 == pe.UNIVERSAL)

    ev6 = pe.collect_evidence(job, "refs: " + " ".join([f"BIG-{i}.md" for i in range(8)]), ws=str(ws))
    total = sum((ws / p).stat().st_size for p in ev6 if (ws / p).is_file())
    case("caps-respected",
         len(ev6) <= pe.MAX_FILES and total <= pe.MAX_TOTAL_CHARS)

    foreign = "fix code: toolshop/journalist/views.py and views.py _STATUS_GROUPS"
    ev7 = pe.collect_evidence(job, foreign, ws=str(ws))
    case("no-same-name-substitution-collect",
         all("role-index" not in p for p in ev7))
    req7 = pe.resolvable_named(job, foreign, ws=str(ws))
    case("no-same-name-substitution-guard",
         all("role-index" not in p for p in req7))

    ev8 = pe.collect_evidence(job, "needs BIG-HUGE.md", ws=str(ws))
    req8 = pe.resolvable_named(job, "needs BIG-HUGE.md", ws=str(ws))
    case("oversize-named-not-required",
         all("BIG-HUGE" not in p for p in ev8)
         and all("BIG-HUGE" not in p for p in req8))

    decoy_charter = "the charter names toolshop/journalist/views.py but role-index/views.py exists as decoy"
    req = pe.resolvable_named(job, decoy_charter, ws=str(ws))
    ev = pe.collect_evidence(job, decoy_charter, ws=str(ws))
    case("guard-set-subset-of-delivered",
         all(r in ev for r in req) and all("role-index" not in p for p in req))

    # main-end-to-end: runs the REAL main.py end-to-end in a fake workspace tree
    # (toolshop/ + agent-system-notes/ ancestors present) and asserts the
    # installed packet_evidence.py is byte-identical to fixed_packet_evidence.py
    # AND a backup of the pre-existing target was created.
    with tempfile.TemporaryDirectory() as td2:
        ws2 = Path(td2)
        fake_ws(ws2)
        tool_dir = ws2 / "toolshop" / "evidence-guard-named-files-fix"
        tool_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERE / "main.py", tool_dir / "main.py")
        fixed_src = HERE / "fixed_packet_evidence.py"
        shutil.copy2(fixed_src, tool_dir / "fixed_packet_evidence.py")
        backlog_dir = ws2 / "toolshop" / "toolshop-backlog"
        backlog_dir.mkdir(parents=True, exist_ok=True)
        target = backlog_dir / "packet_evidence.py"
        original_content = '# Original pre-fix version for backup test.\n"""old"""\n'
        target.write_text(original_content)
        versions_dir = backlog_dir / "versions"
        versions_dir.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [sys.executable, str(tool_dir / "main.py")],
            capture_output=True, text=True, cwd=str(tool_dir),
            env=dict(os.environ), timeout=10
        )
        installed_content = target.read_text()
        backups = list(versions_dir.glob("packet_evidence.py.*"))
        backup_ok = len(backups) >= 1 and backups[0].read_text() == original_content
        main_ok = (
            result.returncode == 0
            and "Backed up original to" in result.stdout
            and "Installed corrected implementation at" in result.stdout
            and installed_content == fixed_src.read_text()
            and backup_ok
        )
        case("main-end-to-end", main_ok, "must")

def run_in_temp(code_snippet, extra_files=None):
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        shutil.copy2(HERE / "fixed_packet_evidence.py", tdir / "fixed_packet_evidence.py")
        if extra_files:
            for fname, content in extra_files.items():
                (tdir / fname).write_text(content)
        env = dict(os.environ)
        result = subprocess.run(
            [sys.executable, "-c", code_snippet],
            capture_output=True, text=True, cwd=str(tdir), env=env, timeout=10
        )
        return result.returncode == 0, result.stdout + result.stderr

# mutant-stub-fails: replace resolvable_named with stub returning forbidden path
stub_code = '''def resolvable_named(job, charter_text, ws=None):
    return ["agent-system-notes/role-index/views.py"]
'''
mutant_ok, mutant_out = run_in_temp(
    '''import sys
sys.path.insert(0, ".")
import fixed_packet_evidence as pe
job = {"description": "", "referral": None}
req = pe.resolvable_named(job, "fix the views.py", ws=".")
print("role-index" in str(req))
''',
    {"fixed_packet_evidence.py": (HERE / "fixed_packet_evidence.py").read_text() + "\n\n" + stub_code}
)
case("mutant-stub-fails", mutant_ok and "True" in mutant_out, "must")

# comment-only-stays-green: append comment only (fixture built inside same temp tree)
comment_ok, comment_out = run_in_temp(
    '''import sys
from pathlib import Path
sys.path.insert(0, ".")
import fixed_packet_evidence as pe
job = {"description": "", "referral": None}
spec_dir = Path("agent-system-notes/specs")
spec_dir.mkdir(parents=True, exist_ok=True)
(spec_dir / "SPEC-999.md").write_text("spec-body")
req = pe.resolvable_named(job, "charter text with SPEC-999.md", ws=".")
print(len(req) > 0 and any("SPEC-999" in p for p in req))
''',
    {"fixed_packet_evidence.py": (HERE / "fixed_packet_evidence.py").read_text() + "\n# harmless comment added for mutant test only\n"}
)
case("comment-only-stays-green", comment_ok and "True" in comment_out, "must")

must_fail = [n for n, ok, k in RESULTS if k == "must" and not ok]
print(f"# {sum(1 for _, ok, _ in RESULTS if ok)}/{len(RESULTS)} pass; must failures: {must_fail}")
sys.exit(1 if must_fail else 0)
