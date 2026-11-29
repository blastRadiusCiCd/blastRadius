# Startup wiring: everything the node needs must come back by
# itself after a reboot or power loss. Idempotent. Run as admin.
$ErrorActionPreference = 'Continue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
$log = Join-Path $kit 'startup-log.txt'
function Log($m) { "$(Get-Date -Format o) $m" | Out-File $log -Append; Write-Host $m }
Log "=== startup wiring start ==="

# 1. Power: never sleep or hibernate on AC power.
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 30
Log "power plan: no sleep/hibernate on AC"

# 2. Tailscale: service must be automatic (it is by default; enforce).
Set-Service Tailscale -StartupType Automatic -ErrorAction SilentlyContinue
Log "tailscale service: automatic"

# 3. Scheduled tasks (run at logon, restart on failure):
#    - vitals logger (ships with the claim-loop package; placeholder
#      task is registered disabled until the logger exists)
#    - claim loop (same: registered when the loop package lands)
# Core node tasks run as SYSTEM at BOOT - no logon required, so a
# reboot or power loss returns the node to duty at the login screen.
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings  = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Hours 0)
$trigger   = New-ScheduledTaskTrigger -AtStartup
foreach ($name in 'NodeVitals','NodeClaimLoop') {
  $script = Join-Path $kit "$name.ps1"
  if (Test-Path $script) {
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`""
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
    Log "task $name registered (script present)"
  } else {
    Log "task $name SKIPPED for now (no $name.ps1 yet - registered when its package lands)"
  }
}

# 4. Ollama: installed app already registers its own startup entry;
#    verify presence and report.
$run = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -ErrorAction SilentlyContinue
if ($run -and ($run.PSObject.Properties.Name -match 'Ollama')) { Log "ollama startup entry: present" }
else { Log "ollama startup entry: NOT FOUND in HKCU Run (check tray app settings: launch at login)" }

Log "=== startup wiring done ==="
Log "NOTE: core tasks now run as SYSTEM at boot - no logon needed for the loop. Full desktop-session auto-logon (Sysinternals Autologon) remains an optional separate step."
