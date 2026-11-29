# Intake assembly note: the code under test is read from the
# sibling entry file (the exact bytes this battery verified);
# all cases and assertions are unchanged from the author battery.
#!/usr/bin/env python3
# DRAFT battery - wave 3, 2026-11-29. Not batteried-in, not promoted.
# RETARGETED 2026-11-29 to DRAFT-REV2-2026-11-29.md (no case changes were
# needed: the REV2 fixes — Ollama probe exit code, verify()/classify()
# HTTP parity — are exactly what the existing fixtures assert). See
# RESULTS-REV2-2026-11-29.md beside this file.
# RETARGETED 2026-11-29 to DRAFT-REV3-2026-11-29.md: fixture 7
# (config-override) added exactly as specified in the REV3 battery plan,
# plus an import-no-side-effects case proving the REV3 fix for the
# import-time mkdir defect. See RESULTS-REV3-2026-11-29.md beside this
# file.

import sys
import tempfile
from pathlib import Path
import importlib.util
import re
import io
import contextlib
import os
import subprocess


MD_PATH = Path(__file__).parent / "door_restore.py"


def extract_draft_code(md_path: Path) -> str:
    if not md_path.exists():
        raise RuntimeError(f"Markdown not found at {md_path}")
    with open(md_path, encoding="utf-8") as f:
        content = f.read()
    blocks = re.findall(r"(?s)```python\s*(.*?)\s*```", content)
    if not blocks:
        raise RuntimeError("No python code block found in markdown")
    largest = max(blocks, key=len)
    return largest.strip()


class ProbeMocker:
    def __init__(self, fixture, after_action_fixture=None):
        self.fixture = fixture.copy()
        self.after = after_action_fixture.copy() if after_action_fixture else None
        self.current = self.fixture.copy()
        self.action_performed = False

    def ping_reachable(self):
        return self.current.get("ping", False)

    def ssh_probe(self):
        return self.current.get("ssh", False)

    def get_service_states(self):
        services = self.current.get("services", {})
        if not services:
            return {"ssh": "unknown", "docker": "unknown", "ollama": "unknown"}
        return services.copy()

    def is_heartbeat_fresh(self):
        age = self.current.get("heartbeat_age", 9999)
        return age < 45

    def run_through_door(self, remote_cmd):
        if "curl" in remote_cmd and "/api/tags" in remote_cmd:
            ok = self.current.get("ollama_http", False)
            out = "ok" if ok else "fail"
            return (ok, out)
        # Action commands are matched BEFORE the is-active query: the
        # REV2 act() command combines both in one remote string
        # ("sudo systemctl start ...; sudo systemctl is-active ..."), so
        # checking is-active first shadowed the start branch and the
        # simulated repair never registered.
        if "sudo systemctl start" in remote_cmd or "sudo systemctl restart ollama" in remote_cmd:
            self.action_performed = True
            if self.after:
                self.current = self.after.copy()
            return (True, "active active active")
        if "systemctl is-active" in remote_cmd:
            states = self.get_service_states()
            vals = [states.get(s, "unknown") for s in ("ssh", "docker", "ollama")]
            return (True, " ".join(vals))
        if "test -f" in remote_cmd:
            # Heartbeat age query (REV3 format extension): the command
            # names the path being statted; answer from the fixture's
            # per-path heartbeat_ages map when present, else the single
            # heartbeat_age value.
            m = re.search(r"test -f (\S+)", remote_cmd)
            ages = self.current.get("heartbeat_ages", {})
            if m and m.group(1) in ages:
                return (True, str(ages[m.group(1)]))
            age = self.current.get("heartbeat_age", 9999)
            return (True, str(age))
        return (True, "")

    def time_sleep(self, secs):
        pass


def apply_mocks(module, mocker):
    module.ping_reachable = mocker.ping_reachable
    module.ssh_probe = mocker.ssh_probe
    module.get_service_states = mocker.get_service_states
    module.is_heartbeat_fresh = mocker.is_heartbeat_fresh
    module.run_through_door = mocker.run_through_door
    module.time.sleep = mocker.time_sleep


def restore_mocks(module, originals):
    for k, v in originals.items():
        if k == "time":
            module.time.sleep = v.sleep
        else:
            setattr(module, k, v)


def main():
    if not MD_PATH.exists():
        print("FAIL bootstrap: markdown not found")
        return 1

    draft_code = MD_PATH.read_text(encoding="utf-8")

    cases = [
        "classify-tailnet-down",
        "classify-wsl-down",
        "classify-services-down",
        "classify-ollama-app-down",
        "classify-stale-heartbeat",
        "classify-healthy",
        "classify-config-override",
        "import-no-side-effects",
        "human-step-emitted-only-for-wsl",
        "verify-true-only-for-healthy",
        "main-healthy-exits-zero-no-act",
        "main-services-down-performs-restart-and-exits-zero",
    ]
    pass_count = 0
    results = {}

    with tempfile.TemporaryDirectory() as tmp_str:
        tmpdir = Path(tmp_str)
        py_path = tmpdir / "door_restore.py"
        py_path.write_text(draft_code)

        spec = importlib.util.spec_from_file_location("door_restore", str(py_path))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        module.LOG_PATH = tmpdir / "door-restore.log"
        module.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

        originals = {
            "ping_reachable": module.ping_reachable,
            "ssh_probe": module.ssh_probe,
            "get_service_states": module.get_service_states,
            "is_heartbeat_fresh": module.is_heartbeat_fresh,
            "run_through_door": module.run_through_door,
            "time": module.time,
            "act": module.act,
            "verify": module.verify,
            "classify": module.classify,
            "human_ubuntu_launch": module.human_ubuntu_launch,
            "main": module.main,
        }

        fixtures = {
            "tailnet-down": {"ping": False, "ssh": False, "services": {}, "ollama_http": False, "heartbeat_age": 9999, "expected": "TAILNET-DOWN"},
            "wsl-down": {"ping": True, "ssh": False, "services": {}, "ollama_http": False, "heartbeat_age": 9999, "expected": "WSL-DOWN"},
            "services-down": {"ping": True, "ssh": True, "services": {"ssh": "active", "docker": "inactive", "ollama": "active"}, "ollama_http": True, "heartbeat_age": 12, "expected": "SERVICES-DOWN"},
            "ollama-app-down": {"ping": True, "ssh": True, "services": {"ssh": "active", "docker": "active", "ollama": "active"}, "ollama_http": False, "heartbeat_age": 8, "expected": "OLLAMA-APP-DOWN"},
            "stale-heartbeat": {"ping": True, "ssh": True, "services": {"ssh": "active", "docker": "active", "ollama": "active"}, "ollama_http": True, "heartbeat_age": 183, "expected": "SERVICES-DOWN"},
            "healthy": {"ping": True, "ssh": True, "services": {"ssh": "active", "docker": "active", "ollama": "active"}, "ollama_http": True, "heartbeat_age": 7, "expected": "HEALTHY"},
        }

        # classify cases
        for name, key in [
            ("classify-tailnet-down", "tailnet-down"),
            ("classify-wsl-down", "wsl-down"),
            ("classify-services-down", "services-down"),
            ("classify-ollama-app-down", "ollama-app-down"),
            ("classify-stale-heartbeat", "stale-heartbeat"),
            ("classify-healthy", "healthy"),
        ]:
            restore_mocks(module, originals)
            fixture = fixtures[key]
            mocker = ProbeMocker(fixture)
            apply_mocks(module, mocker)
            module.LOG_PATH.write_text("")
            try:
                got = module.classify()
                expected = fixture["expected"]
                if got == expected:
                    results[name] = (True, "")
                    pass_count += 1
                    print(f"PASS {name}")
                else:
                    results[name] = (False, f"got {got} not {expected}")
                    print(f"FAIL {name}: got {got} not {expected}")
            except Exception as e:
                results[name] = (False, f"exception: {e}")
                print(f"FAIL {name}: exception {e}")

        # classify config-override (REV3 battery plan, fixture 7): the
        # module's REAL is_heartbeat_fresh runs with CONFIG taken from
        # the fixture; the mocked door answers the per-path ages from
        # heartbeat_ages. Age 30 at the override path exceeds the
        # configured 10s threshold -> SERVICES-DOWN, even though 30 is
        # fresh under the 45s default and the default path reports a
        # fresh age of 5.
        restore_mocks(module, originals)
        config_override_fixture = {
            "config": {"heartbeat_path": "/tmp/door-restore-test/hb-override", "heartbeat_max_age_s": 10},
            "ping": True, "ssh": True,
            "services": {"ssh": "active", "docker": "active", "ollama": "active"},
            "ollama_http": True,
            "heartbeat_ages": {"/tmp/door-restore-test/hb-override": 30, "~/.cache/ymfm/heartbeat": 5},
            "expected": "SERVICES-DOWN",
        }
        try:
            mocker = ProbeMocker(config_override_fixture)
            apply_mocks(module, mocker)
            module.is_heartbeat_fresh = originals["is_heartbeat_fresh"]
            old_config = module.CONFIG
            module.CONFIG = dict(config_override_fixture["config"])
            module.LOG_PATH.write_text("")
            try:
                got = module.classify()
            finally:
                module.CONFIG = old_config
            expected = config_override_fixture["expected"]
            if got == expected:
                results["classify-config-override"] = (True, "")
                pass_count += 1
                print("PASS classify-config-override")
            else:
                results["classify-config-override"] = (False, f"got {got} not {expected}")
                print(f"FAIL classify-config-override: got {got} not {expected}")
        except Exception as e:
            results["classify-config-override"] = (False, f"exception: {e}")
            print(f"FAIL classify-config-override: exception {e}")

        # import side-effect check (REV3 fix: mkdir moved into log(), so
        # a bare import must create nothing). Import the extracted module
        # in a subprocess with HOME pointed at a fresh temp dir and
        # assert no fleet/ tree appears under it.
        try:
            with tempfile.TemporaryDirectory() as home_dir:
                env = dict(os.environ, HOME=home_dir)
                r = subprocess.run(
                    [sys.executable, "-c", "import door_restore"],
                    cwd=str(tmpdir), env=env,
                    capture_output=True, text=True, timeout=30,
                )
                created = (Path(home_dir) / "fleet").exists()
                if r.returncode == 0 and not created:
                    results["import-no-side-effects"] = (True, "")
                    pass_count += 1
                    print("PASS import-no-side-effects")
                else:
                    detail = f"rc={r.returncode} fleet_created={created} stderr={r.stderr.strip()[:200]}"
                    results["import-no-side-effects"] = (False, detail)
                    print(f"FAIL import-no-side-effects: {detail}")
        except Exception as e:
            results["import-no-side-effects"] = (False, f"exception: {e}")
            print(f"FAIL import-no-side-effects: exception {e}")

        # human step test
        restore_mocks(module, originals)
        human_msg = "HUMAN STEP: Launch the Ubuntu-24.04 app AS ADMINISTRATOR on the home laptop and leave the window open."
        test_classes = ["TAILNET-DOWN", "WSL-DOWN", "SERVICES-DOWN", "OLLAMA-APP-DOWN"]
        emitted = {}
        try:
            for cls in test_classes:
                module.LOG_PATH.write_text("")
                dummy_fix = {"ping": True, "ssh": True, "services": {"ssh": "active", "docker": "active", "ollama": "active"}, "ollama_http": True, "heartbeat_age": 10}
                mocker = ProbeMocker(dummy_fix)
                apply_mocks(module, mocker)
                buf = io.StringIO()
                with contextlib.redirect_stderr(buf):
                    module.act(cls)
                out = buf.getvalue()
                log_txt = module.LOG_PATH.read_text()
                emitted[cls] = (human_msg in out) or (human_msg in log_txt)
            only_wsl = emitted.get("WSL-DOWN", False) and not any(emitted.get(c, False) for c in test_classes if c != "WSL-DOWN")
            if only_wsl:
                results["human-step-emitted-only-for-wsl"] = (True, "")
                pass_count += 1
                print("PASS human-step-emitted-only-for-wsl")
            else:
                results["human-step-emitted-only-for-wsl"] = (False, f"emitted map {emitted}")
                print(f"FAIL human-step-emitted-only-for-wsl: emitted map {emitted}")
        except Exception as e:
            results["human-step-emitted-only-for-wsl"] = (False, f"exception: {e}")
            print(f"FAIL human-step-emitted-only-for-wsl: exception {e}")

        # verify test
        restore_mocks(module, originals)
        verify_ok = True
        verify_detail = ""
        try:
            for name, fix_d in fixtures.items():
                mocker = ProbeMocker(fix_d)
                apply_mocks(module, mocker)
                module.LOG_PATH.write_text("")
                got = module.verify()
                want = (name == "healthy")
                if got != want:
                    verify_ok = False
                    verify_detail = f"{name} returned {got} (want {want})"
                    break
            if verify_ok:
                results["verify-true-only-for-healthy"] = (True, "")
                pass_count += 1
                print("PASS verify-true-only-for-healthy")
            else:
                results["verify-true-only-for-healthy"] = (False, verify_detail)
                print(f"FAIL verify-true-only-for-healthy: {verify_detail}")
        except Exception as e:
            results["verify-true-only-for-healthy"] = (False, f"exception: {e}")
            print(f"FAIL verify-true-only-for-healthy: exception {e}")

        # main healthy
        restore_mocks(module, originals)
        try:
            healthy_fix = fixtures["healthy"]
            mocker = ProbeMocker(healthy_fix)
            apply_mocks(module, mocker)
            module.LOG_PATH.write_text("")
            act_count = [0]
            orig_act = module.act
            def counted_act(cls):
                act_count[0] += 1
                return orig_act(cls)
            module.act = counted_act
            ret = module.main()
            if ret == 0 and act_count[0] == 0:
                results["main-healthy-exits-zero-no-act"] = (True, "")
                pass_count += 1
                print("PASS main-healthy-exits-zero-no-act")
            else:
                results["main-healthy-exits-zero-no-act"] = (False, f"ret={ret} acts={act_count[0]}")
                print(f"FAIL main-healthy-exits-zero-no-act: ret={ret} acts={act_count[0]}")
        except Exception as e:
            results["main-healthy-exits-zero-no-act"] = (False, f"exception: {e}")
            print(f"FAIL main-healthy-exits-zero-no-act: exception {e}")

        # main services-down with recovery
        restore_mocks(module, originals)
        try:
            svc_fix = fixtures["services-down"]
            healthy_fix = fixtures["healthy"]
            mocker = ProbeMocker(svc_fix, after_action_fixture=healthy_fix)
            apply_mocks(module, mocker)
            module.LOG_PATH.write_text("")
            ret = module.main()
            if ret == 0 and mocker.action_performed:
                results["main-services-down-performs-restart-and-exits-zero"] = (True, "")
                pass_count += 1
                print("PASS main-services-down-performs-restart-and-exits-zero")
            else:
                results["main-services-down-performs-restart-and-exits-zero"] = (False, f"ret={ret} action_performed={mocker.action_performed}")
                print(f"FAIL main-services-down-performs-restart-and-exits-zero: ret={ret} action_performed={mocker.action_performed}")
        except Exception as e:
            results["main-services-down-performs-restart-and-exits-zero"] = (False, f"exception: {e}")
            print(f"FAIL main-services-down-performs-restart-and-exits-zero: exception {e}")

    total = len(cases)
    print(f"BATTERY DOOR-RESTORE: {pass_count}/{total} PASS")
    return 0 if pass_count == total else 1


if __name__ == "__main__":
    sys.exit(main())
