# Final kit: installs the loop + vitals (names the startup
# wiring already expects), WSL config, and the first local
# model. Idempotent. Run as admin.
$ErrorActionPreference = 'Continue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
New-Item -ItemType Directory -Force $kit | Out-Null
$log = Join-Path $kit 'final-log.txt'
function Log($m) { "$(Get-Date -Format o) $m" | Out-File $log -Append; Write-Host $m }
Log "=== final kit start ==="
Copy-Item (Join-Path $PSScriptRoot 'NodeVitals.ps1') (Join-Path $kit 'NodeVitals.ps1') -Force
Copy-Item (Join-Path $PSScriptRoot 'NodeClaimLoop.ps1') (Join-Path $kit 'NodeClaimLoop.ps1') -Force
Copy-Item (Join-Path $PSScriptRoot 'NodeWatch.ps1') (Join-Path $kit 'NodeWatch.ps1') -Force
Log "loop + vitals + watch installed to laptop-kit"
# Register the SYSTEM boot tasks now that the scripts exist.
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings  = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Hours 0)
$trigger   = New-ScheduledTaskTrigger -AtStartup
foreach ($name in 'NodeVitals','NodeClaimLoop') {
  $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $kit "$name.ps1")`""
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
  Start-ScheduledTask -TaskName $name
  Log "task $name registered (SYSTEM, at startup) and started"
}
# WSL: cap resources, install Ubuntu if absent (may need reboot).
@{ } | Out-Null
$wslcfg = "[wsl2]`nmemory=8GB`nprocessors=4`nswap=2GB"
$wslcfg | Out-File (Join-Path $env:USERPROFILE '.wslconfig') -Encoding ascii
Log ".wslconfig written (8GB / 4 cpu cap)"
$distros = (wsl --list --quiet) -replace "`0",''
if ($distros -match 'Ubuntu') { Log "WSL Ubuntu: already present" }
else { Log "WSL Ubuntu: installing (a reboot may be required; re-run this kit after any reboot)"; wsl --install -d Ubuntu --no-launch 2>&1 | Out-File $log -Append }
# First local model (3B, local-only, no account).
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if ($ollama) { Log "pulling llama3.2:3b ..."; ollama pull llama3.2:3b 2>&1 | Out-File $log -Append; Log "model pull done" }
else { Log "ollama not on PATH in this shell - pull skipped; run 'ollama pull llama3.2:3b' in a fresh terminal" }
Log "=== final kit done ==="
