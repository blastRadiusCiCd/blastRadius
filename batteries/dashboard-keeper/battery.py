#!/usr/bin/env python3
"""Battery for the dashboard-keeper toolshop package (off-box tests).

Covers: feed tool internals (hash, sha256sum parsing, dry-run on the
real local feeds), the scp push form, keeper script invariants
(single instance, scheduled-task relaunch, no Start-Process of the
watches, log + status paths, 30s loop), install script invariants
(hidden window style, blue-console fix re-applied, no-window check),
and the renderer stale-feed patches in both watch scripts.
"""

import json
import subprocess
import sys
from pathlib import Path

DK = Path(__file__).resolve().parent
sys.path.insert(0, str(DK))
import feed_push  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def read(p):
    return p.read_text(encoding="utf-8-sig", errors="replace")


# --- feed tool internals -------------------------------------------------
check("sha256 of empty input",
      feed_push.sha256_bytes(b"") ==
      "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
check("parse_sha256sum normal line",
      feed_push.parse_sha256sum(
          "6776d375af549fd4ff99106ac12c3ebfa43ef7387195cc500f90caf115d9364f  /x/y.json\n")
      == "6776d375af549fd4ff99106ac12c3ebfa43ef7387195cc500f90caf115d9364f")
check("parse_sha256sum garbage -> None",
      feed_push.parse_sha256sum("not a hash") is None)
check("parse_sha256sum empty -> None", feed_push.parse_sha256sum("") is None)
check("scp form used (SCP_BASE)",
      feed_push.SCP_BASE[0] == "scp" and "-P" in feed_push.SCP_BASE)
check("two feeds configured", len(feed_push.FEEDS) == 2 and
      {f["name"] for f in feed_push.FEEDS} == {"agents", "imperatives"})
src_fp = read(DK / "feed_push.py")
check("push verifies via bash-door read-back", "def remote_hash" in src_fp
      and "ymfm-ssh.sh" in src_fp)
check("push converges if a landed push verifies late",
      "check before pushing again" in src_fp)

proc = subprocess.run([sys.executable, str(DK / "feed_push.py"), "--dry-run"],
                      capture_output=True, text=True, timeout=120)
dry_ok, dry_detail = False, proc.stderr.strip()[:120]
try:
    summary = json.loads(proc.stdout.strip().splitlines()[-1])
    dry_ok = proc.returncode == 0 and all(
        f.get("ok") and f.get("generated_at") for f in summary["feeds"].values())
    dry_detail = f"rc={proc.returncode}"
except (ValueError, IndexError, KeyError) as exc:
    dry_detail = str(exc)
check("feed tool --dry-run on real local feeds", dry_ok, dry_detail)

# --- keeper invariants ---------------------------------------------------
keeper = read(DK / "DashboardKeeper.ps1")
check("keeper single-instance mutex", "System.Threading.Mutex" in keeper
      and "DashboardKeeper" in keeper)
check("keeper relaunches via scheduled task",
      "Start-ScheduledTask" in keeper)
keeper_code = "\n".join(l for l in keeper.splitlines()
                        if not l.strip().startswith("#"))
check("keeper never Start-Process-es a watch",
      "Start-Process" not in keeper_code)
check("keeper writes log", "dashboard-keeper.log" in keeper)
check("keeper writes status json", "keeper.json" in keeper)
check("keeper loop is 30s", "Start-Sleep -Seconds 30" in keeper)
check("keeper dedups (kills extras)", "DEDUP" in keeper
      and "Stop-Process" in keeper)
check("keeper watches both dashboards",
      "'NodeWatch'" in keeper and "'ImperativesWatch'" in keeper)

# --- install invariants --------------------------------------------------
install = read(DK / "install-keeper.ps1")
check("install registers hidden window style",
      "-WindowStyle Hidden" in install)
check("install re-applies blue console fix",
      "fix-blue-console.ps1" in install)
check("install verifies no window", "MainWindowHandle" in install
      and "no-window check" in install)
check("install registers DashboardKeeper task",
      "Register-ScheduledTask" in install and "DashboardKeeper" in install)

# --- blue console fix ----------------------------------------------------
fix = read(DK / "fix-blue-console.ps1")
check("blue fix forces conhost delegation",
      "DelegationConsole" in fix
      and "{B23D10C0-E52E-411E-9D5B-C09FDF709C7D}" in fix)
check("blue fix sets PS blue colors", "ColorTable01" in fix
      and "0x00562401" in fix)

# --- renderer stale patches ----------------------------------------------
for fname in ("NodeWatch.ps1", "ImperativesWatch.ps1"):
    src = read(DK / fname)
    check(f"{fname}: STALE marker present", "STALE" in src
          and "showing last known" in src)
    check(f"{fname}: old 20m blanking gate removed",
          "TotalMinutes -lt 20) { $arows" not in src
          and "TotalMinutes -lt 20) { $data" not in src)

failed = [r for r in RESULTS if not r[1]]
print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
sys.exit(1 if failed else 0)
