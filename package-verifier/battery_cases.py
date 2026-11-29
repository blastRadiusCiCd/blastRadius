# Intake assembly note: the code under test is read from the
# sibling entry file (the exact bytes this battery verified);
# all cases and assertions are unchanged from the author battery.
# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted. Do not name any person or AI system as author anywhere.
# RETARGETED 2026-11-29 to PKG-VERIFIER-DRAFT-REV2-2026-11-29.md. Case 5
# (undeclared) now passes via the UNDECLARED-SCOPE/exit-3 branch — the
# REV2 behavior the wave-3 review required; the case already accepted
# either verdict form. See RESULTS-REV2-2026-11-29.md beside this file.
# RETARGETED 2026-11-29 (wave 5a) to PKG-VERIFIER-DRAFT-REV3-2026-11-29.md.
# Case 1 (whole-good) corrected to the ratified WHOLE-FILE ruling's
# canonical construction: no embedded STATED-HASH; the whole-file hash
# rides in a sidecar passed via --sidecar. Case 4 (085-reproduction)
# corrected in the follow-up run: it now expects MALFORMED (exit 4) per
# REV3 spec item 4 — the ruling supersedes the former MISMATCH +
# PROBABLE-CAUSE expectation for the WHOLE-FILE + embedded-STATED-HASH
# shape. No other case edited. See RESULTS-REV3-2026-11-29.md beside
# this file.
import sys
import subprocess
import tempfile
import hashlib
import json
from pathlib import Path
from typing import Optional, Tuple


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def extract_draft_code(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8", errors="replace")
    blocks = []
    in_block = False
    current = []
    for line in text.splitlines():
        if line.strip().startswith("```python"):
            in_block = True
            current = []
            continue
        if in_block and line.strip().startswith("```"):
            in_block = False
            blocks.append("\n".join(current))
            continue
        if in_block:
            current.append(line)
    if not blocks:
        raise RuntimeError("No python code block found in draft")
    return max(blocks, key=len)


def run_verifier(verifier_path: Path, package_path: Path, sidecar: Optional[Path] = None) -> Tuple[str, int]:
    cmd = [sys.executable, str(verifier_path), str(package_path)]
    if sidecar:
        cmd.extend(["--sidecar", str(sidecar)])
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=verifier_path.parent)
    return result.stdout.strip(), result.returncode


def main() -> int:
    entry_path = Path(__file__).parent / "verify_package.py"
    if not entry_path.exists():
        print("FAIL bootstrap: verify_package.py not present beside battery")
        return 1

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        verifier_code = entry_path.read_text(encoding="utf-8")
        verifier_path = tmp / "verify_package.py"
        verifier_path.write_text(verifier_code, encoding="utf-8")

        common_header = """#!/usr/bin/env python3
# FROM: battery@test.com
# TO: test-verifier
# SUBJECT: Battery test fixture
# PREREQUISITES: None
# BOUNDARIES: Internal test only
# ADMISSION: Battery use only
# PROVENANCE: Generated for DRAFT battery wave 3
"""

        pass_count = 0
        total_cases = 8

        # 1. fixture-whole-good.py + fixture-whole-good.json
        # Wave 5a ruling construction: HASH-SCOPE: WHOLE-FILE carries NO
        # embedded STATED-HASH; the whole-file hash rides in a sidecar.
        fixture_path = tmp / "fixture-whole-good.py"
        whole_sidecar_path = tmp / "fixture-whole-good.json"
        header = common_header + "# HASH-SCOPE: WHOLE-FILE\n"
        body = '\nprint("Whole file good fixture for battery.")\n'
        final_text = header + body
        fixture_path.write_text(final_text, encoding="utf-8")
        full_h = compute_sha256(final_text.encode("utf-8"))
        whole_sidecar_path.write_text(json.dumps({"sha256": full_h}), encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path, whole_sidecar_path)
        if "VERDICT: VERIFIED" in output and rc == 0:
            print("PASS whole-good")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL whole-good: {rc} {first_line}")

        # 2. fixture-body-good.py
        fixture_path = tmp / "fixture-body-good.py"
        header = common_header + """# HASH-SCOPE: BODY
# BODY-START-MARKER: # === BODY START ===
# BODY-END-MARKER: # === BODY END ===
# STATED-HASH: TBD
"""
        inner_body = 'print("This is the runnable body that would be executed.")\ndef example():\n    return 42\n'
        start_m = "# === BODY START ==="
        end_m = "# === BODY END ==="
        body_part = start_m + "\n" + inner_body + end_m + "\n"
        full_dummy = header.replace("TBD", "0" * 64) + "\n" + body_part
        body_bytes = inner_body.encode("utf-8")
        h = compute_sha256(body_bytes)
        final_text = header.replace("TBD", h) + "\n" + body_part
        fixture_path.write_text(final_text, encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path)
        if "VERDICT: VERIFIED" in output and rc == 0:
            print("PASS body-good")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL body-good: {rc} {first_line}")

        # 3. fixture-sidecar-good.py + sidecar
        fixture_path = tmp / "fixture-sidecar-good.py"
        sidecar_path = tmp / "fixture-sidecar.json"
        header = common_header + """# HASH-SCOPE: SIDECAR
# SIDECAR-HASH-KEY: sha256
"""
        body = '\nprint("Sidecar fixture for battery.")\n'
        final_text = header + body
        fixture_path.write_text(final_text, encoding="utf-8")
        full_h = compute_sha256(final_text.encode("utf-8"))
        sidecar_path.write_text(json.dumps({"sha256": full_h}), encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path, sidecar_path)
        if "VERDICT: VERIFIED" in output and rc == 0:
            print("PASS sidecar-good")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL sidecar-good: {rc} {first_line}")

        # 4. fixture-085-reproduction.py
        fixture_path = tmp / "fixture-085-reproduction.py"
        repro_template = """#!/usr/bin/env python3
# FROM: owner@company.com
# TO: executor-node
# SUBJECT: TASK-0085 - Hash scope test
# TASK-ID: TASK-0085
# HASH-SCOPE: WHOLE-FILE
# BODY-START-MARKER: # === BODY START ===
# BODY-END-MARKER: # === BODY END ===
# STATED-HASH: TBD
# PREREQUISITES: None
# BOUNDARIES: Test fixture only
# ADMISSION: For verification test
# PROVENANCE: Created 2024-01-15 for ARCH-000085 reproduction
# This file deliberately uses the wrong declared scope vs stated hash.

# === BODY START ===
print("This is the runnable body that would be executed.")
def example():
    return 42
# === BODY END ===

# The STATED-HASH above is the SHA-256 of the bytes between the two markers.
# The whole-file hash is different, reproducing the exact 085 mismatch pattern.
"""
        inner_body = 'print("This is the runnable body that would be executed.")\ndef example():\n    return 42\n'
        body_bytes = inner_body.encode("utf-8")
        h = compute_sha256(body_bytes)
        final_text = repro_template.replace("TBD", h)
        fixture_path.write_text(final_text, encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path)
        # Wave 5a ruling (REV3 spec item 4): WHOLE-FILE scope together with
        # an embedded STATED-HASH is MALFORMED (exit 4), checked before any
        # hash computation — the ruling supersedes the former MISMATCH +
        # PROBABLE-CAUSE expectation for this shape; the fixture is kept as
        # the regression case for the ruling.
        if "VERDICT: MALFORMED" in output and rc == 4:
            print("PASS 085-reproduction")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL 085-reproduction: {rc} {first_line}")

        # 5. fixture-undeclared.py
        fixture_path = tmp / "fixture-undeclared.py"
        header = common_header
        body = '\nprint("Undeclared scope test fixture")\n'
        final_text = header + body
        fixture_path.write_text(final_text, encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path)
        first_line = output.split("\n")[0] if output else ""
        if "VERDICT: MALFORMED" in first_line and rc == 4:
            print("PASS undeclared (MALFORMED exit 4)")
            pass_count += 1
        elif "VERDICT: UNDECLARED-SCOPE" in first_line and rc == 3:
            print("PASS undeclared (UNDECLARED-SCOPE exit 3)")
            pass_count += 1
        else:
            print(f"FAIL undeclared: {rc} {first_line}")

        # 6. fixture-malformed-missing-fields.py
        fixture_path = tmp / "fixture-malformed-missing-fields.py"
        header = common_header + "# HASH-SCOPE: WHOLE-FILE\n# STATED-HASH: " + ("0" * 64) + "\n"
        header = header.replace("# BOUNDARIES: Internal test only\n", "")
        header = header.replace("# ADMISSION: Battery use only\n", "")
        body = '\nprint("Malformed missing fields")\n'
        final_text = header + body
        fixture_path.write_text(final_text, encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path)
        if "VERDICT: MALFORMED" in output and rc == 4:
            print("PASS malformed-missing-fields")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL malformed-missing-fields: {rc} {first_line}")

        # 7. fixture-mismatch-no-diagnostic.py
        fixture_path = tmp / "fixture-mismatch-no-diagnostic.py"
        header = common_header + """# HASH-SCOPE: BODY
# BODY-START-MARKER: # === BODY START ===
# BODY-END-MARKER: # === BODY END ===
# STATED-HASH: 0000000000000000000000000000000000000000000000000000000000000000
"""
        inner_body = 'print("Mismatch test body")\n'
        start_m = "# === BODY START ==="
        end_m = "# === BODY END ==="
        body_part = start_m + "\n" + inner_body + end_m + "\n"
        final_text = header + "\n" + body_part
        fixture_path.write_text(final_text, encoding="utf-8")
        output, rc = run_verifier(verifier_path, fixture_path)
        if ("VERDICT: MISMATCH" in output and rc == 2 and
                "matches no other computable scope" in output):
            print("PASS mismatch-no-diagnostic")
            pass_count += 1
        else:
            print(f"FAIL mismatch-no-diagnostic: {rc}")

        # 8. nonexistent package path
        nonexistent = tmp / "nonexistent-package.py"
        output, rc = run_verifier(verifier_path, nonexistent)
        if "VERDICT: MALFORMED" in output and rc == 4:
            print("PASS nonexistent-path")
            pass_count += 1
        else:
            first_line = output.split("\n")[0] if output else ""
            print(f"FAIL nonexistent-path: {rc} {first_line}")

        print(f"BATTERY PKG-VERIFIER: {pass_count}/{total_cases} PASS")
        return 0 if pass_count == total_cases else 1


if __name__ == "__main__":
    sys.exit(main())
