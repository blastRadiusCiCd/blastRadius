# Intake assembly note: the code under test is read from the
# sibling entry file (the exact bytes this battery verified);
# all cases and assertions are unchanged from the author battery.
#!/usr/bin/env python3
# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted. Do not name any person or AI system as author anywhere.
# RETARGETED 2026-11-29: DRAFT_CODE below is the code extracted from
# FI-21-DIAGNOSIS-REV2-2026-11-29.md; load_module now installs the mocks
# AFTER exec (the REV2 code imports subprocess/time and defines ntfy_topic
# itself, which would overwrite pre-exec mocks), and cases 5, 6, 8, 11 are
# corrected to REV2 behavior. See RESULTS-REV2-2026-11-29.md.

import tempfile
import importlib.util
import json
import sys
import re
import os
from pathlib import Path
from datetime import datetime
import subprocess

DRAFT_CODE = (Path(__file__).parent / "fi21_fix.py").read_text(encoding="utf-8")


class FakeCompletedProcess:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

class SubprocessMock:
    def __init__(self, responses=None):
        self.calls = []
        self.responses = responses or []
        self.idx = 0

    def run(self, cmd, capture_output=True, text=True, timeout=None, check=False):
        self.calls.append({"cmd": cmd, "timeout": timeout})
        if self.idx < len(self.responses):
            resp = self.responses[self.idx]
            self.idx += 1
            if isinstance(resp, BaseException):
                raise resp
            return resp
        return FakeCompletedProcess(0, "")

    TimeoutExpired = subprocess.TimeoutExpired


class FakeTime:
    def __init__(self):
        self.sleep_count = 0

    def sleep(self, secs):
        self.sleep_count += 1


def main():
    passes = 0
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        fake_home = tmp_path / "fakehome"
        fake_home.mkdir()
        client_dir = fake_home / "workspace" / "agent-system-notes"
        client_dir.mkdir(parents=True)
        client_py = client_dir / "drive-worker-client.py"
        client_py.write_text("""import sys, json
data = [
    {"name": "doc1.pdf", "createdTime": "2026-11-29T10:00:00Z"},
    {"name": "doc2.pdf", "createdTime": "2026-11-29T11:00:00Z"},
    {"name": "badrow"}
]
print(json.dumps(data))
""")
        client_py.chmod(0o755)
        module_path = tmp_path / "fi21.py"
        module_content = f"""import json
import sys
from pathlib import Path
from datetime import datetime
import time
import os
os.environ["HOME"] = "{fake_home}"
{DRAFT_CODE}
"""
        module_path.write_text(module_content)

        def load_module(ntfy_topic_func, ymfm_ssh_path, subproc_mock, time_mock):
            spec = importlib.util.spec_from_file_location("fi21", str(module_path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            # Mocks are installed AFTER exec: the REV2 code block carries
            # its own `import subprocess` / `import time` and defines
            # ntfy_topic(), all of which would overwrite pre-exec mocks.
            # The functions resolve these names from module globals at
            # call time, so post-exec assignment is effective.
            mod.ntfy_topic = ntfy_topic_func
            mod.YMFM_SSH = ymfm_ssh_path
            mod.subprocess = subproc_mock
            mod.time = time_mock
            mod.json = json
            mod.sys = sys
            mod.Path = Path
            mod.datetime = datetime
            return mod

        # Case 1
        total += 1
        case = "send_ntfy_delivered"
        try:
            ft = FakeTime()
            fs = SubprocessMock([FakeCompletedProcess(0, '{"event":"message"}')])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if res.get("status") == "DELIVERED" and res.get("failure_class") is None and len(fs.calls) == 1:
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 2
        total += 1
        case = "send_ntfy_all_door_down"
        try:
            ft = FakeTime()
            fs = SubprocessMock([
                FakeCompletedProcess(255, "", "Connection refused"),
                FakeCompletedProcess(255, "", "Connection refused"),
                FakeCompletedProcess(255, "", "Connection refused")
            ])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "RETRY" and res.get("failure_class") == "DOOR-DOWN" and
                len(fs.calls) == 3 and ft.sleep_count == 2):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)} sleeps={ft.sleep_count}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 3
        total += 1
        case = "send_ntfy_all_timeout"
        try:
            ft = FakeTime()
            exc = subprocess.TimeoutExpired(["ssh"], 30)
            fs = SubprocessMock([exc, exc, exc])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "RETRY" and res.get("failure_class") == "DOOR-DOWN" and len(fs.calls) == 3):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 4
        total += 1
        case = "send_ntfy_all_no_event"
        try:
            ft = FakeTime()
            fs = SubprocessMock([
                FakeCompletedProcess(0, "ok no event", ""),
                FakeCompletedProcess(0, "ok no event", ""),
                FakeCompletedProcess(0, "ok no event", "")
            ])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "RETRY" and res.get("failure_class") == "NTFY-REJECT" and
                len(fs.calls) == 3 and ft.sleep_count == 2):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 5 (CORRECTED for REV2: a non-255 non-zero rc is NTFY-REJECT
        # and now follows the design's 3-attempt + 8s-sleep cadence; the
        # wave-3 draft returned after a single attempt, which the wave-3
        # review flagged as a MAJOR defect.)
        total += 1
        case = "send_ntfy_rc1"
        try:
            ft = FakeTime()
            fs = SubprocessMock([
                FakeCompletedProcess(1, "", "error"),
                FakeCompletedProcess(1, "", "error"),
                FakeCompletedProcess(1, "", "error")
            ])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "RETRY" and res.get("failure_class") == "NTFY-REJECT" and
                len(fs.calls) == 3 and ft.sleep_count == 2):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)} sleeps={ft.sleep_count}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 6 (CORRECTED for REV2: NO-TOPIC no longer returns FATAL,
        # which bypassed the pending_escalation persistence the design
        # mandates; REV2 returns RETRY/NO-TOPIC so the escalation record
        # is created and persists. Still zero subprocess calls.)
        total += 1
        case = "send_ntfy_no_topic"
        try:
            ft = FakeTime()
            fs = SubprocessMock()
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return None
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "RETRY" and res.get("failure_class") == "NO-TOPIC" and len(fs.calls) == 0):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')} calls={len(fs.calls)}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 7
        total += 1
        case = "send_ntfy_transient_door_then_delivered"
        try:
            ft = FakeTime()
            fs = SubprocessMock([
                FakeCompletedProcess(255, "", "refused"),
                FakeCompletedProcess(0, 'ok "event":"message"', "")
            ])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            res = m.send_ntfy("Title", "Body")
            if (res.get("status") == "DELIVERED" and res.get("failure_class") is None and
                len(fs.calls) == 2 and ft.sleep_count == 1):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: status={res.get('status')} calls={len(fs.calls)} sleeps={ft.sleep_count}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 8 (fixture CORRECTED: the mock must return what the client
        # prints — a JSON array — not the fake client's own source text,
        # which is not JSON and made this case unpassable as written.)
        total += 1
        case = "list_drive_folder_happy"
        try:
            ft = FakeTime()
            client_stdout = json.dumps([
                {"name": "doc1.pdf", "createdTime": "2026-11-29T10:00:00Z"},
                {"name": "doc2.pdf", "createdTime": "2026-11-29T11:00:00Z"},
                {"name": "badrow"}
            ])
            fs = SubprocessMock([FakeCompletedProcess(0, client_stdout, "")])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "x"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            items = m.list_drive_folder("FOLDERID")
            if len(items) == 2 and all(isinstance(x[1], datetime) for x in items):
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: got {len(items)} items")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 9
        total += 1
        case = "list_drive_folder_timeout"
        try:
            ft = FakeTime()
            exc = subprocess.TimeoutExpired(["client"], 45)
            fs = SubprocessMock([exc])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "x"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            raised_ok = False
            try:
                m.list_drive_folder("FOLDERID")
            except RuntimeError as e:
                if "DRIVE-FAIL" in str(e):
                    raised_ok = True
            if raised_ok:
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: did not raise DRIVE-FAIL")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 10
        total += 1
        case = "list_drive_folder_bad_json_and_rc"
        try:
            ft = FakeTime()
            fs1 = SubprocessMock([FakeCompletedProcess(0, "not-valid-json", "")])
            fs1.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "x"
            m1 = load_module(ntf, Path("/fake/ssh"), fs1, ft)
            err1 = False
            try:
                m1.list_drive_folder("ID1")
            except RuntimeError as e:
                if "DRIVE-FAIL" in str(e):
                    err1 = True
            fs2 = SubprocessMock([FakeCompletedProcess(1, "", "error")])
            fs2.TimeoutExpired = subprocess.TimeoutExpired
            m2 = load_module(ntf, Path("/fake/ssh"), fs2, ft)
            err2 = False
            try:
                m2.list_drive_folder("ID2")
            except RuntimeError as e:
                if "DRIVE-FAIL" in str(e):
                    err2 = True
            if err1 and err2:
                print(f"PASS {case}")
                passes += 1
            else:
                print(f"FAIL {case}: nonjson={err1} badrc={err2}")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 11 (CORRECTED: the banned-CLI assertion now ignores
        # docstring mentions — the REV2 code's docstring legitimately
        # names the banned CLI while documenting its removal. The check
        # scans only executable source: module/function docstring lines
        # are blanked via ast before searching.)
        total += 1
        case = "banned_cli_removal"
        try:
            import ast as _ast
            src = module_path.read_text()
            _tree = _ast.parse(src)
            _lines = src.splitlines()
            for _node in _ast.walk(_tree):
                if isinstance(_node, (_ast.Module, _ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
                    _body = getattr(_node, "body", [])
                    if _body and isinstance(_body[0], _ast.Expr) and isinstance(_body[0].value, _ast.Constant) and isinstance(_body[0].value.value, str):
                        for _ln in range(_body[0].lineno - 1, _body[0].end_lineno):
                            _lines[_ln] = ""
            code_only = "\n".join(_lines)
            if "hatch_gws_cli" in code_only:
                print(f"FAIL {case}: contains banned string in executable code")
            else:
                ft = FakeTime()
                fs = SubprocessMock([FakeCompletedProcess(0, "[]", "")])
                fs.TimeoutExpired = subprocess.TimeoutExpired
                def ntf(): return "x"
                m = load_module(ntf, Path("/fake/ssh"), fs, ft)
                m.list_drive_folder("FOLDERID")
                invoked_ok = False
                for call in fs.calls:
                    if any("drive-worker-client.py" in str(arg) for arg in call["cmd"]):
                        invoked_ok = True
                        break
                if invoked_ok:
                    print(f"PASS {case}")
                    passes += 1
                else:
                    print(f"FAIL {case}: did not invoke drive-worker-client.py")
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

        # Case 12 (added 2026-11-29, wave 6b — closes the checker F3
        # proof gap: the BLOCKER shlex-quoting fix was verified in the
        # draft text but no case fed send_ntfy a metacharacter-bearing
        # title/body. Here both fields carry quotes, semicolons,
        # command substitution and backticks; the constructed remote
        # command must round-trip through a POSIX shell lexer to
        # EXACTLY the intended curl argv — any unquoted interpolation
        # would split into extra tokens and fail the equality.)
        total += 1
        case = "send_ntfy_metachar_quoting"
        try:
            import shlex as _shlex
            ft = FakeTime()
            fs = SubprocessMock([FakeCompletedProcess(0, '{"event":"message"}')])
            fs.TimeoutExpired = subprocess.TimeoutExpired
            def ntf(): return "test-topic"
            m = load_module(ntf, Path("/fake/ssh"), fs, ft)
            evil_title = 'Alert "quoted"; $(reboot) `id`'
            evil_body = "Body; rm -rf / $(touch /tmp/pwn) `whoami` 'single' \"double\""
            res = m.send_ntfy(evil_title, evil_body)
            if res.get("status") != "DELIVERED":
                print(f"FAIL {case}: status={res.get('status')} class={res.get('failure_class')}")
            elif len(fs.calls) != 1:
                print(f"FAIL {case}: calls={len(fs.calls)}")
            else:
                remote = fs.calls[0]["cmd"][1]
                expected_argv = [
                    "curl", "-s", "-m", "20",
                    "-H", f"Title: {evil_title}",
                    "-H", "Priority: urgent",
                    "-d", evil_body,
                    "https://ntfy.sh/test-topic",
                ]
                got_argv = _shlex.split(remote)
                if got_argv != expected_argv:
                    print(f"FAIL {case}: remote does not round-trip to the intended argv (unquoted interpolation): {got_argv!r}")
                elif "$(reboot)" in remote and "'" not in remote and '"' not in remote:
                    print(f"FAIL {case}: payload present without any quoting in remote")
                else:
                    print(f"PASS {case}")
                    passes += 1
        except Exception as e:
            print(f"FAIL {case}: {type(e).__name__} {e}")

    print(f"BATTERY FI-21: {passes}/{total} PASS")
    sys.exit(0 if passes == total else 1)

if __name__ == "__main__":
    main()
