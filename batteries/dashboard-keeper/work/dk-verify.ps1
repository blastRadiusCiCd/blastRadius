$ErrorActionPreference = 'SilentlyContinue'
$bus = Join-Path $env:USERPROFILE 'bus'
$procs = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"
foreach ($name in @('NodeWatch', 'ImperativesWatch', 'DashboardKeeper')) {
  $m = @($procs | Where-Object { $_.CommandLine -like "*$name.ps1*" })
  $pids = ($m | ForEach-Object { $_.ProcessId }) -join ','
  $handles = ($m | ForEach-Object { (Get-Process -Id $_.ProcessId).MainWindowHandle }) -join ','
  "WATCH $name count=$($m.Count) pids=$pids window_handles=$handles"
}
$cmds = @(Get-CimInstance Win32_Process -Filter "Name='cmd.exe'")
"CMDPROCS count=$($cmds.Count)"
foreach ($c in $cmds) { "  cmd pid=$($c.ProcessId) :: $($c.CommandLine)" }
foreach ($f in @('agents.json', 'imperatives.json')) {
  $p = Join-Path $bus $f
  if (Test-Path $p) {
    $j = Get-Content $p -Raw -Encoding UTF8 | ConvertFrom-Json
    $age = [math]::Round(((Get-Date) - [datetime]::Parse($j.generated_at)).TotalMinutes, 1)
    "FEED $f generated_at=$($j.generated_at) age_min=$age"
  } else { "FEED $f MISSING" }
}
$kp = Join-Path $bus 'keeper.json'
if (Test-Path $kp) { "KEEPERJSON $(Get-Content $kp -Raw)" } else { "KEEPERJSON MISSING" }
$log = Join-Path $env:USERPROFILE 'laptop-kit\dashboard-keeper.log'
if (Test-Path $log) { "KEEPERLOG tail:"; Get-Content $log -Tail 8 }
foreach ($t in @('NodeWatch', 'ImperativesWatch', 'DashboardKeeper')) {
  $task = Get-ScheduledTask -TaskName $t
  if ($task) { "TASK $t state=$($task.State)" } else { "TASK $t MISSING" }
}
