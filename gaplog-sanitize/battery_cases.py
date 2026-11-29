# Intake assembly note: the code under test is read from the
# sibling entry file (the exact bytes this battery verified);
# all cases and assertions are unchanged from the author battery.
# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted. Do not name any person or AI system as author anywhere.
# RETARGETED 2026-11-29 to GAPLOG-SANITIZE-DRAFT-REV2-2026-11-29.md;
# case 3 corrected to REV2 post-scan semantics. See
# RESULTS-REV2-2026-11-29.md beside this file.
import tempfile
import re
import importlib.util
import sys
from pathlib import Path

DRAFT_CODE = (Path(__file__).parent / "sanitize_prose.py").read_text(encoding="utf-8")

def extract_largest_python(md_path: Path) -> str:
    try:
        text = md_path.read_text(encoding="utf-8")
        blocks = re.findall(r"```python\s*(.*?)```", text, re.DOTALL)
        if blocks:
            return max(blocks, key=len).strip()
    except Exception:
        pass
    return DRAFT_CODE


def make_scanner():
    def scan(bundle_path: str):
        bundle = Path(bundle_path)
        hits = []
        for file_path in bundle.rglob("*.md"):
            if not file_path.is_file():
                continue
            rel = str(file_path.relative_to(bundle))
            lines = file_path.read_text(encoding="utf-8").splitlines()
            for i, line_text in enumerate(lines, 1):
                if "HARDMARKER" in line_text:
                    hits.append({
                        "class": "HARD",
                        "file": rel,
                        "line": i,
                        "text": line_text
                    })
                if "SOFTMARKER" in line_text:
                    hits.append({
                        "class": "SOFT",
                        "file": rel,
                        "line": i,
                        "text": line_text
                    })
        return hits
    return scan


def make_replacement_table(sanitize_module, bundle_root: Path, replacements: dict):
    table = {}
    for rel_file, line_repls in replacements.items():
        file_path = bundle_root / rel_file
        lines = file_path.read_text(encoding="utf-8").splitlines(keepends=True)
        for line_no, repl_text in line_repls.items():
            orig_line = lines[line_no - 1]
            sha = sanitize_module._compute_line_sha(orig_line)
            key = (rel_file, line_no, sha)
            table[key] = repl_text
    return table


module_temp = tempfile.TemporaryDirectory()
passed = 0
try:
    mod_dir = Path(module_temp.name)
    mod_file = mod_dir / "sanitize_prose.py"
    draft_code = DRAFT_CODE
    mod_file.write_text(draft_code, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("sanitize_prose", str(mod_file))
    sanitize = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sanitize)
    original_load = sanitize._load_replacement_table

    # Case 1: Happy path: one HARD prose hit with a table entry
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            content = "Header line.\nThe mission uses " + "se" + "at HARDMARKER.\nFooter.\n"
            gaplog.write_text(content, encoding="utf-8")
            repl_text = "The mission uses " + "se" + "at [SANITIZED]."
            table = make_replacement_table(sanitize, bundle_root, {"GAP-LOG.md": {2: repl_text}})
            sanitize._load_replacement_table = lambda: table
            scanner = make_scanner()
            record = sanitize.apply_sanitize_transform(str(bundle_root), scanner)
            if record.get("verified_clean") is not True:
                raise AssertionError("verified_clean not True")
            if record.get("applied_to") != ["GAP-LOG.md"]:
                raise AssertionError(f"applied_to wrong: {record.get('applied_to')}")
            if "GAP-LOG.md" not in record.get("files", {}):
                raise AssertionError("GAP-LOG.md not in files")
            data = record["files"]["GAP-LOG.md"]
            if data.get("lines_changed") != [2]:
                raise AssertionError("lines_changed wrong")
            if "2" not in data.get("original_line_hashes", {}):
                raise AssertionError("original_line_hashes missing line 2")
            if not data.get("result_hash"):
                raise AssertionError("result_hash missing")
            if "HARDMARKER" in gaplog.read_text(encoding="utf-8") or repl_text not in gaplog.read_text(encoding="utf-8"):
                raise AssertionError("file content not replaced correctly")
        print("PASS happy_path_prose_hard_hit")
        passed += 1
    except Exception as e:
        print(f"FAIL happy_path_prose_hard_hit: {type(e).__name__}: {e}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 2: HARD prose hit with NO table entry
    # (Structure fixed: the wave-3 version caught RuntimeError OUTSIDE the
    # TemporaryDirectory block, so its file-integrity check read a deleted
    # temp dir and crashed the battery with FileNotFoundError before any
    # later case could run. The catch now happens inside the with block.)
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            content = "Header.\nThe mission uses " + "se" + "at HARDMARKER.\nFooter.\n"
            gaplog.write_text(content, encoding="utf-8")
            sanitize._load_replacement_table = lambda: {}
            scanner = make_scanner()
            raised = False
            try:
                sanitize.apply_sanitize_transform(str(bundle_root), scanner)
            except RuntimeError:
                raised = True
            if not raised:
                print("FAIL hard_hit_no_table_entry: did not raise RuntimeError")
            elif "HARDMARKER" not in gaplog.read_text(encoding="utf-8"):
                print("FAIL hard_hit_no_table_entry: file was partially edited")
            else:
                print("PASS hard_hit_no_table_entry")
                passed += 1
    except Exception as e:
        print(f"FAIL hard_hit_no_table_entry: wrong exception {type(e).__name__}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 3: HARD hit in a non-prose file (notes.md)
    # CORRECTED for REV2: the wave-3 draft's post-scan only re-checked
    # prose files, so a surviving non-prose HARD hit still produced
    # verified_clean=True — the wave-3 review's MAJOR finding. REV2's
    # post-scan counts ANY remaining HARD hit and fails the build with
    # RuntimeError, matching the docstring contract. The transform must
    # not modify the non-prose file (or the clean prose file) either way.
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            (bundle_root / "notes.md").write_text("Note with HARDMARKER in non-prose.\n", encoding="utf-8")
            (bundle_root / "GAP-LOG.md").write_text("Clean prose log.\n", encoding="utf-8")
            sanitize._load_replacement_table = original_load
            scanner = make_scanner()
            try:
                sanitize.apply_sanitize_transform(str(bundle_root), scanner)
                raise AssertionError("did not raise RuntimeError for remaining non-prose HARD hit")
            except RuntimeError:
                pass  # expected: post-scan verification fails the build
            if "HARDMARKER" not in (bundle_root / "notes.md").read_text(encoding="utf-8"):
                raise AssertionError("non-prose file was incorrectly modified")
            if (bundle_root / "GAP-LOG.md").read_text(encoding="utf-8") != "Clean prose log.\n":
                raise AssertionError("clean prose file was modified")
        print("PASS hard_hit_in_non_prose_file")
        passed += 1
    except Exception as e:
        print(f"FAIL hard_hit_in_non_prose_file: {type(e).__name__}: {e}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 4: Source tree outside the bundle root is never written
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            outside = tdir / "GAP-LOG.md"
            outside_content = "Outside file with HARDMARKER - must stay unchanged.\n"
            outside.write_text(outside_content, encoding="utf-8")
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            gaplog.write_text("Inside bundle HARDMARKER line.\n", encoding="utf-8")
            repl = "Inside bundle [SANITIZED] line."
            table = make_replacement_table(sanitize, bundle_root, {"GAP-LOG.md": {1: repl}})
            sanitize._load_replacement_table = lambda: table
            scanner = make_scanner()
            record = sanitize.apply_sanitize_transform(str(bundle_root), scanner)
            if "HARDMARKER" in gaplog.read_text(encoding="utf-8"):
                raise AssertionError("inside bundle not sanitized")
            if outside.read_text(encoding="utf-8") != outside_content:
                raise AssertionError("outside file was modified")
        print("PASS outside_bundle_file_unchanged")
        passed += 1
    except Exception as e:
        print(f"FAIL outside_bundle_file_unchanged: {type(e).__name__}: {e}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 5: Hit line number out of range
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            gaplog.write_text("Line1\nLine2\nLine3\n", encoding="utf-8")
            def out_of_range_scanner(_):
                return [{"class": "HARD", "file": "GAP-LOG.md", "line": 100, "text": "outofrange"}]
            sanitize._load_replacement_table = lambda: {}
            sanitize.apply_sanitize_transform(str(bundle_root), out_of_range_scanner)
            print("FAIL hit_line_out_of_range: did not raise ValueError")
    except ValueError:
        print("PASS hit_line_out_of_range")
        passed += 1
    except Exception as e:
        print(f"FAIL hit_line_out_of_range: wrong exception {type(e).__name__}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 6: Bundle path that does not exist
    try:
        scanner = make_scanner()
        sanitize.apply_sanitize_transform("/nonexistent/bundle/path/here", scanner)
        print("FAIL nonexistent_bundle_path: did not raise FileNotFoundError")
    except FileNotFoundError:
        print("PASS nonexistent_bundle_path")
        passed += 1
    except Exception as e:
        print(f"FAIL nonexistent_bundle_path: wrong exception {type(e).__name__}")

    # Case 7: SOFT-class hits in GAP-LOG.md are not transformed
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            gaplog.write_text("Log line with SOFTMARKER only.\n", encoding="utf-8")
            sanitize._load_replacement_table = original_load
            scanner = make_scanner()
            record = sanitize.apply_sanitize_transform(str(bundle_root), scanner)
            if record.get("verified_clean") is not True:
                raise AssertionError("verified_clean not True")
            if record.get("applied_to") != []:
                raise AssertionError("applied_to should be empty for SOFT hit")
            if "SOFTMARKER" not in gaplog.read_text(encoding="utf-8"):
                raise AssertionError("SOFT hit line was incorrectly transformed")
        print("PASS soft_hits_ignored")
        passed += 1
    except Exception as e:
        print(f"FAIL soft_hits_ignored: {type(e).__name__}: {e}")
    finally:
        sanitize._load_replacement_table = original_load

    # Case 8: Multiple HARD hits on the SAME line (added 2026-11-29,
    # wave 6b — closes the checker F2 proof gap: REV2 collects changes
    # against the original line content so a second hit record for an
    # already-collected line still resolves its table key; the wave-3
    # draft re-read the replaced line, missed the key, and raised.)
    # The scanner here reports one hit per marker occurrence, the way
    # a span-reporting scanner does: line 2 carries two HARD spans and
    # therefore produces two hit records for the same line.
    try:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bundle_root = tdir / "bundle"
            bundle_root.mkdir()
            gaplog = bundle_root / "GAP-LOG.md"
            content = ("Header line.\n"
                       "Alpha HARDMARKER and beta HARDMARKER both on one line.\n"
                       "Footer.\n")
            gaplog.write_text(content, encoding="utf-8")

            def span_scanner(bundle_path: str):
                bundle = Path(bundle_path)
                hits = []
                for file_path in bundle.rglob("*.md"):
                    if not file_path.is_file():
                        continue
                    rel = str(file_path.relative_to(bundle))
                    for i, line_text in enumerate(
                            file_path.read_text(encoding="utf-8").splitlines(), 1):
                        for _ in range(line_text.count("HARDMARKER")):
                            hits.append({"class": "HARD", "file": rel,
                                         "line": i, "text": line_text})
                        if "SOFTMARKER" in line_text:
                            hits.append({"class": "SOFT", "file": rel,
                                         "line": i, "text": line_text})
                return hits

            repl_text = "Alpha [SANITIZED] and beta [SANITIZED] both on one line."
            table = make_replacement_table(sanitize, bundle_root, {"GAP-LOG.md": {2: repl_text}})
            sanitize._load_replacement_table = lambda: table
            record = sanitize.apply_sanitize_transform(str(bundle_root), span_scanner)
            if record.get("verified_clean") is not True:
                raise AssertionError("verified_clean not True (post-scan not clean)")
            if record.get("applied_to") != ["GAP-LOG.md"]:
                raise AssertionError(f"applied_to wrong: {record.get('applied_to')}")
            data = record["files"]["GAP-LOG.md"]
            if data.get("lines_changed") != [2]:
                raise AssertionError(f"lines_changed wrong (line must be replaced exactly once): {data.get('lines_changed')}")
            orig_sha = sanitize._compute_line_sha("Alpha HARDMARKER and beta HARDMARKER both on one line.\n")
            if data.get("original_line_hashes", {}).get("2") != orig_sha:
                raise AssertionError("original_line_hashes[2] is not the sha of the original line")
            final_text = gaplog.read_text(encoding="utf-8")
            if "HARDMARKER" in final_text:
                raise AssertionError("HARDMARKER span survived the transform")
            if repl_text not in final_text:
                raise AssertionError("replacement text missing from transformed file")
        print("PASS multiple_hits_same_line")
        passed += 1
    except Exception as e:
        print(f"FAIL multiple_hits_same_line: {type(e).__name__}: {e}")
    finally:
        sanitize._load_replacement_table = original_load

    print(f"BATTERY GAPLOG-SANITIZE: {passed}/8 PASS")
    sys.exit(0 if passed == 8 else 1)
finally:
    module_temp.cleanup()
