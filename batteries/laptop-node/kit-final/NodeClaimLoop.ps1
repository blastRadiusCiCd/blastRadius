# NodeClaimLoop - the personal bus claim loop (walking skeleton).
# Runs as SYSTEM at boot. Claims package dirs from bus\inbox by
# atomic rename to bus\doing, runs the registered handler, and
# lands the package in bus\outbox with an ack, or bus\dead with
# a failure record. Handler v1: smoke - verifies package
# contents hash if present and acks. Real handlers register in
# handlers.ps1 as they are built; the loop contract never
# changes: claim by rename, one ack per package, dead is final.
$ErrorActionPreference = 'SilentlyContinue'
$bus = Join-Path (Split-Path $PSScriptRoot -Parent) 'bus'
foreach ($d in 'inbox','doing','outbox','dead') { New-Item -ItemType Directory -Force (Join-Path $bus $d) | Out-Null }
$noted = @{}
$heartbeat = Join-Path $bus 'heartbeat.json'
$events = Join-Path $bus 'events.log'
function Note($pkgName, $what) { "$(Get-Date -Format o)|$pkgName|$what" | Out-File $events -Append }
while ($true) {
  @{ ts=(Get-Date -Format o); node='ymfm'; loop='alive' } | ConvertTo-Json | Out-File $heartbeat
  $pkg = Get-ChildItem (Join-Path $bus 'inbox') -Directory | Sort-Object Name | Select-Object -First 1
  if ($pkg) {
    $doing = Join-Path (Join-Path $bus 'doing') $pkg.Name
    try { Move-Item -LiteralPath $pkg.FullName -Destination $doing -ErrorAction Stop } catch { if (-not $noted.ContainsKey($pkg.Name)) { $noted[$pkg.Name] = $true; Note $pkg.Name "claim FAILED - $($_.Exception.Message)" }; Start-Sleep 5; continue }
    Note $pkg.Name 'picked up from the inbox'
    # Handler v2: envelope validation (the J1 contract).
    $ok = $true; $note = 'validated and acknowledged'
    $manifest = Join-Path $doing 'package.json'
    if (-not (Test-Path $manifest)) { $ok = $false; $note = 'failed rule: package.json missing' }
    else {
      try {
        $m = Get-Content $manifest -Raw | ConvertFrom-Json
        foreach ($f in 'id','kind','route','risk','created','payload') {
          if (-not $m.PSObject.Properties.Name.Contains($f)) { $ok = $false; $note = "failed rule: required field '$f' missing"; break }
        }
        if ($ok -and $m.id -ne $pkg.Name) { $ok = $false; $note = 'failed rule: id does not match folder name' }
        if ($ok -and @('code','check','research','transport','smoke') -notcontains $m.kind) { $ok = $false; $note = "failed rule: kind '$($m.kind)' not allowed" }
        if ($ok -and @('bus-local','pen-crossing') -notcontains $m.route) { $ok = $false; $note = "failed rule: route '$($m.route)' not allowed" }
        if ($ok -and @('R0','R1','R2') -notcontains $m.risk) { $ok = $false; $note = "failed rule: risk '$($m.risk)' not allowed" }
      } catch { $ok = $false; $note = 'failed rule: package.json unparseable' }
    }
    @{ id=$pkg.Name; ack_ts=(Get-Date -Format o); node='ymfm'; ok=$ok; note=$note; handler='validator-v2' } | ConvertTo-Json | Out-File (Join-Path $doing 'ack.json')
    if ($ok) { Note $pkg.Name 'finished - acknowledged' } else { Note $pkg.Name "set aside - $note" }
    $dest = if ($ok) { 'outbox' } else { 'dead' }
    Move-Item -LiteralPath $doing -Destination (Join-Path (Join-Path $bus $dest) $pkg.Name)
  }
  Start-Sleep -Seconds 10
}
