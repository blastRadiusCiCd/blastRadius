# DashboardKeeper - silent guardian for the two ymfm dashboard windows.
# Loop (30s): keep exactly one NodeWatch and one ImperativesWatch
# window alive (relaunch via their scheduled tasks, never Start-Process
# from a service session), watch bus feed freshness, write a heartbeat
# log + status JSON. Runs hidden via the DashboardKeeper scheduled task.
$ErrorActionPreference = 'SilentlyContinue'

# Single instance: a second keeper exits immediately.
$mutex = New-Object System.Threading.Mutex($false, 'Global\DashboardKeeper')
if (-not $mutex.WaitOne(0, $false)) { exit 0 }

$kit = Join-Path $env:USERPROFILE 'laptop-kit'
$bus = Join-Path $env:USERPROFILE 'bus'
$logPath = Join-Path $kit 'dashboard-keeper.log'
$statusPath = Join-Path $bus 'keeper.json'
$watches = @('NodeWatch', 'ImperativesWatch')
$feedFiles = @{ agents = (Join-Path $bus 'agents.json'); imperatives = (Join-Path $bus 'imperatives.json') }

function Keeper-Log($msg) {
  try {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Add-Content -Path $logPath -Value $line -Encoding UTF8
  } catch {}
}

function Get-WatchProcs($name) {
  $procs = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -like "*$name.ps1*" }
  return @($procs)
}

function Ensure-Watch($name) {
  $procs = Get-WatchProcs $name
  if ($procs.Count -eq 0) {
    Start-ScheduledTask -TaskName $name
    $script:lastActions += "relaunched $name via scheduled task"
    Keeper-Log "RELAUNCH $name (was missing)"
    return 0
  }
  if ($procs.Count -gt 1) {
    # Keep the oldest instance, close the extras.
    $sorted = $procs | Sort-Object CreationDate
    for ($i = 1; $i -lt $sorted.Count; $i++) {
      Stop-Process -Id $sorted[$i].ProcessId -Force
      $script:lastActions += "killed duplicate $name pid $($sorted[$i].ProcessId)"
      Keeper-Log "DEDUP $name killed pid $($sorted[$i].ProcessId)"
    }
    return 1
  }
  return 1
}

function Feed-AgeMin($path) {
  if (-not (Test-Path $path)) { return $null }
  try {
    $j = Get-Content $path -Raw -Encoding UTF8 | ConvertFrom-Json
    return [math]::Round(((Get-Date) - [datetime]::Parse($j.generated_at)).TotalMinutes, 1)
  } catch { return $null }
}

Keeper-Log "START keeper pid $PID"
$lastStaleLog = @{}
while ($true) {
  try {
    $script:lastActions = @()
    $counts = @{}
    foreach ($w in $watches) { $counts[$w] = Ensure-Watch $w }
    $ages = @{}
    foreach ($k in $feedFiles.Keys) {
      $ages[$k] = Feed-AgeMin $feedFiles[$k]
      if ($null -ne $ages[$k] -and $ages[$k] -gt 20) {
        $nowT = Get-Date
        if (-not $lastStaleLog[$k] -or ($nowT - $lastStaleLog[$k]).TotalMinutes -ge 15) {
          Keeper-Log "STALE $k feed is $($ages[$k])m old"
          $lastStaleLog[$k] = $nowT
        }
      }
    }
    $status = [ordered]@{
      ts = (Get-Date).ToString('o')
      keeper_pid = $PID
      nodewatch = $counts['NodeWatch']
      imperativeswatch = $counts['ImperativesWatch']
      agents_age_min = $ages['agents']
      imperatives_age_min = $ages['imperatives']
      last_actions = $script:lastActions
    }
    ($status | ConvertTo-Json) | Set-Content -Path $statusPath -Encoding UTF8
  } catch {
    Keeper-Log "ERROR $($_.Exception.Message)"
  }
  Start-Sleep -Seconds 30
}
