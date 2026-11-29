# ONE-KIT BOOT INSTALLER. Everything the node needs, installed
# and wired to start by itself: loop + vitals at BOOT (SYSTEM,
# no logon needed), watch window at LOGON (pops up on its own),
# power + tailscale set so the node stays awake and reachable.
# Idempotent - safe to re-run any time. Run as admin.
$ErrorActionPreference = 'Continue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
New-Item -ItemType Directory -Force $kit | Out-Null
$log = Join-Path $kit 'boot-install-log.txt'
function Log($m) { "$(Get-Date -Format o) $m" | Out-File $log -Append; Write-Host $m }
Log "=== boot installer start ==="

# 1. Files into place (overwrite - newest always wins).
foreach ($f in 'NodeVitals.ps1','NodeClaimLoop.ps1','NodeWatch.ps1','RUN-WATCH.bat','NodeWatch.ico') {
  Copy-Item (Join-Path $PSScriptRoot $f) (Join-Path $kit $f) -Force
  Log "installed $f"
}

# 2. Power: never sleep or hibernate on AC.
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 30
Log "power: no sleep/hibernate on AC"

# 3. Tailscale service automatic.
Set-Service Tailscale -StartupType Automatic -ErrorAction SilentlyContinue
Log "tailscale: automatic"

# 4. Boot tasks (SYSTEM, at startup, restart on failure).
$sysPrincipal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Hours 0)
$bootTrigger = New-ScheduledTaskTrigger -AtStartup
foreach ($name in 'NodeVitals','NodeClaimLoop') {
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $kit "$name.ps1")`""
  Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $bootTrigger -Principal $sysPrincipal -Settings $settings -Force | Out-Null
  Start-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  Log "boot task $name registered + started"
}

# 5. Watch window at logon: pops up by itself in the user session.
$userPrincipal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$logonTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$watchAction = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NoExit -ExecutionPolicy Bypass -File `"$(Join-Path $kit 'NodeWatch.ps1')`""
Register-ScheduledTask -TaskName 'NodeWatch' -Action $watchAction -Trigger $logonTrigger -Principal $userPrincipal -Settings $settings -Force | Out-Null
Log "logon task NodeWatch registered (window opens at sign-in)"

# 6. Desktop shortcut as a manual fallback.
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'NodeWatch.lnk'))
$sc.TargetPath = Join-Path $kit 'RUN-WATCH.bat'
$sc.IconLocation = "$(Join-Path $kit 'NodeWatch.ico'),0"
$sc.Save()
Log "desktop shortcut created"

Log "=== boot installer done - reboot once to prove it all comes back by itself ==="
