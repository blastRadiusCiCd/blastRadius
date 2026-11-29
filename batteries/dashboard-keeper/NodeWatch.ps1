# NodeWatch v4 - two panels, asterisk divider.
# TOP: tasks (the big picture) - one row per task, newest
# activity first, each row starting with date and time.
# BOTTOM: subtasks - the step-by-step detail, newest first.
# Plain English throughout. Read-only. Ctrl+C closes.
$ErrorActionPreference = 'SilentlyContinue'
# UTF-8 end to end (2026-11-28): bus JSON is UTF-8; without this the
# console codepage mangles non-ASCII characters into mojibake.
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

# SELF-DOCK (2026-11-28): this window opens docked to the Left half of
# the work area, before anything renders. Owner requirement: dashboards
# open side by side, never centered.
try {
  Add-Type @"
using System; using System.Runtime.InteropServices;
public class DockWinLeft {
  [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool repaint);
  [DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a, int p, ref RECT r, int f);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
  $dockWa = New-Object DockWinLeft+RECT
  [DockWinLeft]::SystemParametersInfo(0x0030, 0, [ref]$dockWa, 0) | Out-Null
  $dockHalf = [int](($dockWa.Right - $dockWa.Left) / 2)
  $dockX = $dockWa.Left
  [DockWinLeft]::MoveWindow([DockWinLeft]::GetConsoleWindow(), $dockX, $dockWa.Top, $dockHalf, ($dockWa.Bottom - $dockWa.Top), $true) | Out-Null
} catch {}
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


function Agent-Display($model, $task) {
  if ($model -eq 'qwen2.5:7b-instruct') { return 'SAGE' }
  if ($model -eq 'llama3.2:3b') { return 'DART' }
  if ($model -eq 'nomic-embed-text') { return 'ATLAS' }
  if ($task -eq 'embed-text') { return 'ATLAS' }
  if ($task -in @('extract-fields','classify-sentiment','summarize-text','log-triage')) { return 'DART' }
  return 'OBSIDIAN'
}
function Agent-Of($dir) {
  $model = $null; $task = $null
  $rj = Join-Path $dir 'result.json'
  if (Test-Path $rj) { try { $r = Get-Content $rj -Raw -Encoding UTF8 | ConvertFrom-Json; if ($r.model) { $model = $r.model } } catch {} }
  $pj = Join-Path $dir 'package.json'
  if (Test-Path $pj) { try { $p = Get-Content $pj -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $model -and $p.payload.model) { $model = $p.payload.model }
    if ($p.payload.task) { $task = $p.payload.task } } catch {} }
  return Agent-Display $model $task
}

# PINNED + SCROLL (2026-11-28): AGENTS is locked at the top of the window
# and never moves; everything below it (TASKS, SUBTASKS) is a scrollable
# body. Arrow keys / PgUp / PgDn scroll the body, Home returns to top.
$scroll = 0
while ($true) {
  $now = Get-Date
  $pinned = @()
  $pinned += [pscustomobject]@{ t=""; c='White' }
  $pinned += [pscustomobject]@{ t="  BLAST RADIUS - laptop node (ymfm) - $($now.ToString('dddd MMMM d, h:mm tt'))"; c='White' }
  $pinned += [pscustomobject]@{ t=""; c='White' }
  $pinned += [pscustomobject]@{ t="  AGENTS"; c='Cyan' }
  $ag = Join-Path $bus 'agents.json'
  $arows = $null
  $agAge = $null
  if (Test-Path $ag) { try { $aj = Get-Content $ag -Raw -Encoding UTF8 | ConvertFrom-Json
    $agAge = ((Get-Date) - [datetime]::Parse($aj.generated_at)).TotalMinutes
    $arows = $aj.rows } catch {} }
  if ($arows) {
    $RESMAP = @{ 'Phoenix'='Muse'; 'Rex'='Claude Code'; 'Grok'='xAI Grok'; 'Groq'='Groq'; 'Cami'='Gemini'; 'Nova'='MS 365 Copilot'; 'Logan'='GitHub Copilot'; 'OBSIDIAN'='Ubuntu WSL2'; 'SAGE'='Qwen 2.5 7B'; 'DART'='Llama 3.2 3B'; 'ATLAS'='Nomic Embed'; 'FORGE'='GitHub'; 'FLARE'='Cloudflare' }
    $W = 100; try { $W = [Console]::WindowWidth } catch {}
    if ($W -lt 70) { $W = 70 }
    $extra = $W - 70
    $aw = 12 + [int]($extra * 0.4)
    $rw = 14 + ($extra - [int]($extra * 0.4))
    $fmt = "  {0,-$aw} {1,5} {2,5} {3,5} {4,4} {5,6} {6,-$rw} {7,-8}"
    $pinned += [pscustomobject]@{ t=($fmt -f 'AGENT', 'FREE', 'LIVE', 'CAP%', '/HR', 'TASKS', 'RESOURCE', 'STATE'); c='DarkGray' }
    if ($null -ne $agAge -and $agAge -ge 20) { $pinned += [pscustomobject]@{ t="  *** STALE - agents feed is $([int]$agAge)m old - showing last known ***"; c='Yellow' } }
    $arows | ForEach-Object {
      $free = if ($null -eq $_.free) { '-' } else { $_.free }
      $capPct = if ($null -eq $_.cap_pct) { '-' } else { "$($_.cap_pct)%" }
      $col = if ($_.state -eq 'WORKING') { 'White' } elseif ($_.state -eq 'BLOCKED') { 'Red' } elseif ($_.state -eq 'ASSIGNED-QUEUED') { 'Yellow' } else { 'DarkGray' }
      $tasksN = if ($null -eq $_.tasks) { '-' } else { $_.tasks }
      $res = if ($_.resource) { $_.resource } elseif ($RESMAP.ContainsKey($_.name)) { $RESMAP[$_.name] } else { '' }
      $stateDisp = if ($_.state -eq 'BLOCKED') { 'BLOCKED' } elseif ($_.live -gt 0) { 'WORKING' } elseif ($_.state -eq 'ASSIGNED-QUEUED' -or $_.state -eq 'QUEUED') { 'QUEUED' } elseif ($null -ne $_.free -and $_.free -eq 0 -and $_.live -eq 0) { 'OFFLINE' } else { 'IDLE' }
      $col = if ($stateDisp -eq 'WORKING') { 'White' } elseif ($stateDisp -eq 'BLOCKED') { 'Red' } elseif ($stateDisp -eq 'QUEUED') { 'Yellow' } else { 'DarkGray' }
      $pinned += [pscustomobject]@{ t=($fmt -f $_.name, $free, $_.live, $capPct, $_.done_hr, $tasksN, $res, $stateDisp); c=$col } } }
  else { $pinned += [pscustomobject]@{ t="  Agents feed not live yet."; c='DarkGray' } }

  $body = @()
  $body += [pscustomobject]@{ t=""; c='White' }
  $body += [pscustomobject]@{ t="  ************************************************************"; c='DarkGray' }
  $body += [pscustomobject]@{ t=""; c='White' }
  $tfmt = "  {0,-7}   {1,-8} {2,-26} {3}"
  $body += [pscustomobject]@{ t="  TASKS - RUNNING"; c='Cyan' }
  $body += [pscustomobject]@{ t=($tfmt -f 'TIME', 'AGENT', 'TASK', 'STATUS'); c='DarkGray' }
  $running = @()
  $doingNames = @{}
  $doingNow = Join-Path $bus 'doing'
  if (Test-Path $doingNow) { Get-ChildItem $doingNow -Directory | ForEach-Object {
    $doingNames[$_.Name] = $true
    $running += [pscustomobject]@{ ts=$_.LastWriteTime.ToString('o'); text=(Nice-Name $_.Name); agent=(Agent-Of $_.FullName); status='running' } } }
  # The claim cycle holds doing/ for seconds at a time, so an
  # empty folder does not mean an idle node. Fall back to the
  # newest bus events: a package whose latest event is a claim
  # is running; if nothing is running, show the newest packages
  # deferred RIGHT NOW (latest event is a deferral and the
  # package is still waiting in the inbox), with the real
  # reason - the section never reads empty while the loop cycles.
  $evPath = Join-Path $bus 'events.log'
  if (Test-Path $evPath) {
    $latest = @{}
    foreach ($line in (Get-Content $evPath -Tail 200)) {
      $pp = $line -split '\|', 3
      if ($pp.Count -eq 3 -and $pp[1]) { $latest[$pp[1]] = @{ ts = $pp[0]; what = $pp[2] } }
    }
    $claimed = @($latest.GetEnumerator() | Where-Object { $_.Value.what -match '^(claimed|picked up)' } |
      Sort-Object { $_.Value.ts } -Descending)
    foreach ($e in $claimed) {
      if (-not $doingNames.ContainsKey($e.Key)) {
        $running += [pscustomobject]@{ ts=$e.Value.ts; text=(Nice-Name $e.Key); agent=''; status='running' } } }
    if (-not $running) {
      $inboxNames = @{}
      $inboxNow = Join-Path $bus 'inbox'
      if (Test-Path $inboxNow) { Get-ChildItem $inboxNow -Directory | ForEach-Object { $inboxNames[$_.Name] = $true } }
      $defs = @($latest.GetEnumerator() | Where-Object { ($_.Value.what -match '^disposition (defer|hold)' -or $_.Value.what -match '^gate v2 defer') -and $inboxNames.ContainsKey($_.Key) } |
        Sort-Object { $_.Value.ts } -Descending | Select-Object -First 3)
      foreach ($e in $defs) {
        $why = if ($e.Value.what -match 'free RAM') { 'low memory' } elseif ($e.Value.what -match 'temp|defer_hot') { 'heat gate' } elseif ($e.Value.what -match 'heavy lock') { 'heavy slot busy' } elseif ($e.Value.what -match 'stale') { 'vitals stale' } else { '' }
        $st = if ($why) { "deferred - $why" } else { 'deferred' }
        $running += [pscustomobject]@{ ts=$e.Value.ts; text=(Nice-Name $e.Key); agent=''; status=$st } }
    }
  }
  if ($running) { $running | Select-Object -First 5 | ForEach-Object { $body += [pscustomobject]@{ t=($tfmt -f (Row-Time $_.ts), $_.agent, $_.text, $_.status); c='Yellow' } } }
  else { $body += [pscustomobject]@{ t="  Nothing running right now."; c='DarkGray' } }
  $body += [pscustomobject]@{ t=""; c='White' }
  $body += [pscustomobject]@{ t="  TASKS"; c='Cyan' }
  $body += [pscustomobject]@{ t=($tfmt -f 'TIME', 'AGENT', 'TASK', 'STATUS'); c='DarkGray' }
  $tasks = @()
  $out = Join-Path $bus 'outbox'
  if (Test-Path $out) { Get-ChildItem $out -Directory | ForEach-Object {
    $ack = Join-Path $_.FullName 'ack.json'
    if (Test-Path $ack) { try { $a = Get-Content $ack -Raw | ConvertFrom-Json
      $tasks += [pscustomobject]@{ ts=$a.ack_ts; text=(Nice-Name $a.id); status='done'; pri=1; agent=(Agent-Of $_.FullName); c='Green' } } catch {} } } }
  $doing = Join-Path $bus 'doing'
  if (Test-Path $doing) { Get-ChildItem $doing -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.LastWriteTime.ToString('o'); text=(Nice-Name $_.Name); status='running'; pri=0; agent=(Agent-Of $_.FullName); c='Yellow' } } }
  $inbox = Join-Path $bus 'inbox'
  if (Test-Path $inbox) { Get-ChildItem $inbox -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.CreationTime.ToString('o'); text=(Nice-Name $_.Name); status='waiting'; pri=2; agent=(Agent-Of $_.FullName); c='DarkGray' } } }
  $dead = Join-Path $bus 'dead'
  if (Test-Path $dead) { Get-ChildItem $dead -Directory | ForEach-Object {
    $tasks += [pscustomobject]@{ ts=$_.LastWriteTime.ToString('o'); text=(Nice-Name $_.Name); status='set aside'; pri=3; agent=(Agent-Of $_.FullName); c='Red' } } }
  $tasks = $tasks | Sort-Object pri, @{Expression='ts'; Descending=$true} | Select-Object -First 20
  if ($tasks) { $tasks | ForEach-Object { $body += [pscustomobject]@{ t=($tfmt -f (Row-Time $_.ts), $_.agent, $_.text, $_.status); c=$_.c } } }
  else { $body += [pscustomobject]@{ t="  No tasks yet."; c='DarkGray' } }
  $body += [pscustomobject]@{ t=""; c='White' }
  $vs = Join-Path $kit 'vitals-state.json'
  if (Test-Path $vs) { try { $v = Get-Content $vs -Raw | ConvertFrom-Json
    $cpuW = if ($v.cpu_pct -lt 30) { "resting" } elseif ($v.cpu_pct -lt 70) { "working steadily" } else { "working hard" }
    $headW = if ($v.headroom) { "ready for more work" } else { "at its limit - new work waits" }
    $body += [pscustomobject]@{ t="  Laptop: $cpuW - $headW"; c='DarkGray' } } catch {} }

  $cap = [Console]::WindowHeight - $pinned.Count - 1
  if ($cap -lt 3) { $cap = 3 }
  $maxScroll = [Math]::Max(0, $body.Count - $cap)
  if ($scroll -gt $maxScroll) { $scroll = $maxScroll }
  if ($scroll -lt 0) { $scroll = 0 }
  Clear-Host
  $pinned | ForEach-Object { Write-Host $_.t -ForegroundColor $_.c }
  $body | Select-Object -Skip $scroll -First $cap | ForEach-Object { Write-Host $_.t -ForegroundColor $_.c }
  if ($body.Count -gt $cap) {
    $last = $scroll + [Math]::Min($cap, $body.Count - $scroll)
    Write-Host "  rows $($scroll + 1)-$last of $($body.Count) - arrow keys scroll, Home = top - Ctrl+C closes" -ForegroundColor DarkGray
  } else {
    Write-Host "  (read-only - Ctrl+C closes; the system keeps running)" -ForegroundColor DarkGray
  }
  $redraw = $false
  for ($i = 0; $i -lt 10 -and -not $redraw; $i++) {
    Start-Sleep -Milliseconds 500
    try {
      while ([Console]::KeyAvailable) {
        $k = [Console]::ReadKey($true)
        switch ($k.Key) {
          'DownArrow' { $scroll++; $redraw = $true }
          'UpArrow'   { $scroll--; $redraw = $true }
          'PageDown'  { $scroll += $cap; $redraw = $true }
          'PageUp'    { $scroll -= $cap; $redraw = $true }
          'Home'      { $scroll = 0; $redraw = $true }
          'End'       { $scroll = 99999; $redraw = $true }
        }
      }
    } catch { Start-Sleep -Seconds 4; break }
  }
}
