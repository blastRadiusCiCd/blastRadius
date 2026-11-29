# ImperativesWatch v2 - second dashboard: the owner's authority, executed.
# TOP: imperatives with % complete, ETA, start and time pending.
# BOTTOM: outstanding items with owner, ETA, start and time pending.
# PEND is computed at render time from START vs now, so it ages live.
# Read-only. Ctrl+C closes.
$ErrorActionPreference = 'SilentlyContinue'
# UTF-8 end to end (2026-11-28): the bus JSON is UTF-8; without this the
# console codepage mangles every non-ASCII character into mojibake.
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

# SELF-DOCK (2026-11-28): this window opens docked to the Right half of
# the work area, before anything renders. Owner requirement: dashboards
# open side by side, never centered.
try {
  Add-Type @"
using System; using System.Runtime.InteropServices;
public class DockWinRight {
  [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool repaint);
  [DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a, int p, ref RECT r, int f);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
  $dockWa = New-Object DockWinRight+RECT
  [DockWinRight]::SystemParametersInfo(0x0030, 0, [ref]$dockWa, 0) | Out-Null
  $dockHalf = [int](($dockWa.Right - $dockWa.Left) / 2)
  $dockX = $dockWa.Left + $dockHalf
  [DockWinRight]::MoveWindow([DockWinRight]::GetConsoleWindow(), $dockX, $dockWa.Top, $dockHalf, ($dockWa.Bottom - $dockWa.Top), $true) | Out-Null
} catch {}
$bus = Join-Path $env:USERPROFILE 'bus'

function Short($s, $n) {
  # Word-boundary trim: never clip mid-word (2026-11-28).
  if ($s.Length -le $n) { return $s }
  $cut = $s.Substring(0, $n - 3)
  $sp = $cut.LastIndexOf(' ')
  if ($sp -gt 0) { $cut = $cut.Substring(0, $sp) }
  return $cut + '...'
}
function Start-Text($s) {
  if ($null -eq $s -or "$s" -eq '') { return '-' }
  try { $d = [datetime]::Parse($s) } catch { return '-' }
  if ("$s".Length -eq 10) { return $d.ToString('MM-dd') }
  return $d.ToString('MM-dd HH:mm')
}
function Pend-Text($s) {
  if ($null -eq $s -or "$s" -eq '') { return '-' }
  try { $d = [datetime]::Parse($s) } catch { return '-' }
  $ts = (Get-Date) - $d
  if ($ts.TotalMinutes -lt 1) { return '0m' }
  if ($ts.TotalMinutes -lt 60) { return "{0}m" -f [int]$ts.TotalMinutes }
  if ($ts.TotalHours -lt 24) { return "{0}h" -f [int]$ts.TotalHours }
  return "{0}d {1}h" -f $ts.Days, $ts.Hours
}

# PINNED + SCROLL (2026-11-28): IMPERATIVES is locked at the top of the
# window, whole section always visible; OUTSTANDING below it is a
# scrollable body showing every row. Arrow keys / PgUp / PgDn scroll
# the body, Home returns to top.
$scroll = 0
while ($true) {
  $now = Get-Date
  $pinned = @()
  $pinned += [pscustomobject]@{ t=""; c='White' }
  $pinned += [pscustomobject]@{ t="  BLAST RADIUS - imperatives - $($now.ToString('dddd MMMM d, h:mm tt'))"; c='White' }
  $pinned += [pscustomobject]@{ t=""; c='White' }
  $ij = Join-Path $bus 'imperatives.json'
  $data = $null
  $ijAge = $null
  if (Test-Path $ij) { try { $j = Get-Content $ij -Raw -Encoding UTF8 | ConvertFrom-Json
    $ijAge = ((Get-Date) - [datetime]::Parse($j.generated_at)).TotalMinutes
    $data = $j } catch {} }
  $body = @()
  if ($data) {
    $pinned += [pscustomobject]@{ t="  IMPERATIVES"; c='Cyan' }
    if ($null -ne $ijAge -and $ijAge -ge 20) { $pinned += [pscustomobject]@{ t="  *** STALE - imperatives feed is $([int]$ijAge)m old - showing last known ***"; c='Yellow' } }
    $pinned += [pscustomobject]@{ t=("  {0,11} {1,-30} {2,6} {3,5} {4,-8}" -f 'START', 'NAME', 'PEND', 'DONE', 'ETA'); c='DarkGray' }
    $data.imperatives | ForEach-Object {
      $eta = if ($null -eq $_.eta) { '-' } else { $_.eta }
      $pinned += [pscustomobject]@{ t=("  {0,11} {1,-30} {2,6} {3,4}% {4,-8}" -f (Start-Text $_.start), (Short $_.name 30), (Pend-Text $_.start), $_.pct, $eta); c='White' } }
    $body += [pscustomobject]@{ t=""; c='White' }
    $body += [pscustomobject]@{ t="  ************************************************************"; c='DarkGray' }
    $body += [pscustomobject]@{ t=""; c='White' }
    $body += [pscustomobject]@{ t="  OUTSTANDING"; c='Cyan' }
    # Item column takes whatever width the docked window actually has
    # (2026-11-28: the fixed 30-char column clipped names mid-word).
    $itemW = [Math]::Max(30, [Console]::WindowWidth - 42)
    $ofmt = "  {0,11} {1,-8} {2,-$itemW} {3,6} {4}"
    $body += [pscustomobject]@{ t=($ofmt -f 'START', 'OWNER', 'ITEM', 'PEND', 'ETA'); c='DarkGray' }
    $out = @($data.outstanding)
    $out | ForEach-Object {
      $eta = if ($null -eq $_.eta) { '-' } else { $_.eta }
      $body += [pscustomobject]@{ t=($ofmt -f (Start-Text $_.start), $_.owner, (Short $_.item $itemW), (Pend-Text $_.start), $eta); c='White' } }
    $body += [pscustomobject]@{ t=""; c='White' }
    $m = $data.metrics
    $body += [pscustomobject]@{ t="  Working $($m.seats_working) - Blocked $($m.seats_blocked) - Pen open $($m.pen_rows_open) - Rex budget $($m.rex_budget_used_pct)% - Grok `$$($m.grok_spend_cumulative_usd)"; c='DarkGray' }
    $body += [pscustomobject]@{ t="  ETA basis: $($data.eta_basis)"; c='DarkGray' }
  } else {
    $body += [pscustomobject]@{ t="  Imperatives feed not live yet."; c='DarkGray' }
    $body += [pscustomobject]@{ t=""; c='White' }
  }
  $body += [pscustomobject]@{ t=""; c='White' }
  $body += [pscustomobject]@{ t="  ************************************************************"; c='DarkGray' }
  $body += [pscustomobject]@{ t=""; c='White' }
  $body += [pscustomobject]@{ t="  VITALS - ymfm"; c='Cyan' }
  $vt = 'n/a'; $vp = 'n/a'
  try { $lr = & 'C:\Users\cesco\laptop-kit\lhm-temp.ps1'; if ($lr) { $parts = ($lr -split '\s+'); $vt = $parts[0]; $vp = $parts[1] } } catch {}
  $body += [pscustomobject]@{ t=("  TEMP   core avg {0} C - package {1} C  (LibreHardwareMonitor)" -f $vt, $vp); c='White' }
  $vcpu = 'n/a'
  try { $vcpu = [string](Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average } catch {}
  $body += [pscustomobject]@{ t=("  CPU    {0}%" -f $vcpu); c='White' }
  $vram = 'n/a'
  try { $os = Get-CimInstance Win32_OperatingSystem; $vram = ("{0}% used ({1} GB free)" -f [math]::Round(100 * (1 - $os.FreePhysicalMemory / $os.TotalVisibleMemorySize), 0), [math]::Round($os.FreePhysicalMemory / 1MB, 1)) } catch {}
  $body += [pscustomobject]@{ t=("  RAM    {0}" -f $vram); c='White' }
  $vgpu = 'n/a'
  try { $gj = Invoke-RestMethod -Uri 'http://127.0.0.1:8085/data.json' -TimeoutSec 3
    function Find-GpuLoad($n) { if ($n.SensorId -like '*gpu*' -and $n.SensorId -like '*/load/*') { return $n }; foreach ($c in $n.Children) { $r = Find-GpuLoad $c; if ($r) { return $r } } }
    $gn = Find-GpuLoad $gj; if ($gn) { $vgpu = ($gn.Value -split ' ')[0] + '%' } } catch {}
  $body += [pscustomobject]@{ t=("  GPU    {0}" -f $vgpu); c='White' }
  $vwifi = 'n/a'
  try { $wl = (netsh wlan show interfaces) -join "`n"; if ($wl -match 'Signal\s*:\s*([0-9]+)%') { $vwifi = $Matches[1] + '% signal' } elseif ($wl -match 'State\s*:\s*(\w+)') { $vwifi = $Matches[1] } } catch {}
  $body += [pscustomobject]@{ t=("  WI-FI  {0}" -f $vwifi); c='White' }
  $vdisk = 'n/a'
  try { $dk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"; $vdisk = ("{0} GB free of {1} GB" -f [math]::Round($dk.FreeSpace / 1GB, 0), [math]::Round($dk.Size / 1GB, 0)) } catch {}
  $body += [pscustomobject]@{ t=("  DISK   {0}" -f $vdisk); c='White' }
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
