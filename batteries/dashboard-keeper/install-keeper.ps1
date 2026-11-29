# Install DashboardKeeper on ymfm: register a SILENT hidden scheduled
# task, start it, and verify it runs with NO console window.
# Run on ymfm (any session; the task itself is Interactive-logon so the
# watch relaunches land in the owner's session).
$ErrorActionPreference = 'Stop'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
$keeper = Join-Path $kit 'DashboardKeeper.ps1'
if (-not (Test-Path $keeper)) { throw "keeper script not found: $keeper" }

# Re-apply the classic blue console fix (conhost delegation + PS blue)
# so a reinstall never regresses the watch windows to the black,
# unmovable Windows Terminal shell (Robb, 2026-11-29).
$fix = Join-Path $kit 'fix-blue-console.ps1'
if (Test-Path $fix) { & $fix; Write-Output 'blue console fix applied' }

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$keeper`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([timespan]::Zero) `
  -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
  -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'DashboardKeeper' -Action $action -Trigger $trigger `
  -Settings $settings -Principal $principal -Force | Out-Null
Write-Output 'task registered: DashboardKeeper'

Start-ScheduledTask -TaskName 'DashboardKeeper'
Start-Sleep -Seconds 8

$procs = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
  Where-Object { $_.CommandLine -like '*DashboardKeeper.ps1*' })
Write-Output "keeper processes: $($procs.Count)"
foreach ($p in $procs) {
  $gp = Get-Process -Id $p.ProcessId
  Write-Output "keeper pid $($p.ProcessId) window_handle=$($gp.MainWindowHandle) title='$($gp.MainWindowTitle)'"
  if ($gp.MainWindowHandle -ne 0) { throw "keeper has a visible window (handle $($gp.MainWindowHandle))" }
}
if ($procs.Count -lt 1) { throw 'keeper did not start' }
$bus = Join-Path $env:USERPROFILE 'bus'
$status = Join-Path $bus 'keeper.json'
if (Test-Path $status) { Write-Output "keeper.json: $(Get-Content $status -Raw)" }
Write-Output 'no-window check: PASS'
Write-Output 'install: OK'
