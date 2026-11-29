# NodeWatch v4 - two panels, asterisk divider.
# TOP: tasks (the big picture) - one row per task, newest
# activity first, each row starting with date and time.
# BOTTOM: subtasks - the step-by-step detail, newest first.
# Plain English throughout. Read-only. Ctrl+C closes.
$ErrorActionPreference = 'SilentlyContinue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
$bus = Join-Path $env:USERPROFILE 'bus'

function Row-Time($iso) {
  try { $t = [datetime]::Parse($iso) } catch { return "??:??" }
  $now = Get-Date
  if ($t.Date -eq $now.Date) { return $t.ToString('h:mm tt') }
  return $t.ToString('MMM d h:mm tt')
}
function Nice-Name($id) {
  $s = $id -replace '-', ' '
  return (Get-Culture).TextInfo.ToTitleCase($s.ToLower())
}
function Nice-Step($what) {
  if ($what -like 'smoke-ack*') { return 'checked in and acknowledged' }
  if ($what -like '*mismatch*') { return 'name did not match its papers' }
  if ($what -like '*unparseable*') { return 'its papers could not be read' }
  return $what
}

while ($true) {
 try {
  Clear-Host
  $now = Get-Date
  Write-Host ""
  Write-Host "  BLAST RADIUS - laptop node (ymfm) - $($now.ToString('dddd MMMM d, h:mm tt'))" -ForegroundColor White
  Write-Host ""
  $hbFile = Join-Path $bus 'heartbeat.json'
  $hbAge = $null
  if (Test-Path $hbFile) { try { $hbAge = [int]((Get-Date) - ([datetime]::Parse((Get-Content $hbFile -Raw | ConvertFrom-Json).ts))).TotalSeconds } catch {} }
  if ($null -eq $hbAge) { Write-Host "  !! LOOP NOT RUNNING - no heartbeat found" -ForegroundColor Red }
  elseif ($hbAge -gt 60) { Write-Host "  !! LOOP STALE - last heartbeat $hbAge seconds ago" -ForegroundColor Red }
  Write-Host "  TASKS" -ForegroundColor Cyan
  $tasks = @()
  $out = Join-Path $bus 'outbox'
  if (Test-Path $out) { Get-ChildItem $out -Directory | ForEach-Object {
    $ack = Join-Path $_.FullName 'ack.json'
    if (Test-Path $ack) { try { $a = Get-Content $ack -Raw | ConvertFrom-Json
      $tasks += [pscustomobject]@{ ts=$a.ack_ts; text="$(Nice-Name $a.id) - done"; c='Green' } } catch {} } } }
  $doing = Join-Path $bus 'doing'
  if (Test-Path $doing) { Get-ChildItem $doing -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.LastWriteTime.ToString('o'); text="$(Nice-Name $_.Name) - in progress"; c='Yellow' } } }
  $inbox = Join-Path $bus 'inbox'
  if (Test-Path $inbox) { Get-ChildItem $inbox -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.CreationTime.ToString('o'); text="$(Nice-Name $_.Name) - waiting"; c='DarkGray' } } }
  $dead = Join-Path $bus 'dead'
  if (Test-Path $dead) { Get-ChildItem $dead -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.LastWriteTime.ToString('o'); text="$(Nice-Name $_.Name) - set aside (needs a look)"; c='Red' } } }
  $tasks = $tasks | Sort-Object ts -Descending | Select-Object -First 8
  if ($tasks) { $tasks | ForEach-Object { Write-Host "  $(Row-Time $_.ts)   $($_.text)" -ForegroundColor $_.c } }
  else { Write-Host "  No tasks yet." -ForegroundColor DarkGray }
  Write-Host ""
  Write-Host "  ************************************************************" -ForegroundColor DarkGray
  Write-Host ""
  Write-Host "  SUBTASKS" -ForegroundColor Cyan
  $steps = @()
  $ev = Join-Path $bus 'events.log'
  if (Test-Path $ev) {
    Get-Content $ev -Tail 40 | ForEach-Object {
      $p = $_ -split '\|', 3
      if ($p.Count -eq 3) { $steps += [pscustomobject]@{ ts=$p[0]; text="$(Nice-Name $p[1]) - $(Nice-Step $p[2])" } }
    }
  }
  $steps = $steps | Sort-Object ts -Descending | Select-Object -First 10
  if ($steps) { $steps | ForEach-Object { Write-Host "  $(Row-Time $_.ts)   $($_.text)" -ForegroundColor White } }
  else { Write-Host "  No steps yet - detail will appear here as work moves." -ForegroundColor DarkGray }
  Write-Host ""
  $vs = Join-Path $kit 'vitals-state.json'
  if (Test-Path $vs) { try { $v = Get-Content $vs -Raw | ConvertFrom-Json
    $cpuW = if ($v.cpu_pct -lt 30) { "resting" } elseif ($v.cpu_pct -lt 70) { "working steadily" } else { "working hard" }
    $headW = if ($v.headroom) { "ready for more work" } else { "at its limit - new work waits" }
    Write-Host "  Laptop: $cpuW - $headW" -ForegroundColor DarkGray } catch {} }
  Write-Host "  (read-only - Ctrl+C closes; the system keeps running)" -ForegroundColor DarkGray
 } catch { Write-Host "  (a reading glitched - retrying; the system itself is unaffected)" -ForegroundColor DarkGray }
  Start-Sleep -Seconds 5
}
