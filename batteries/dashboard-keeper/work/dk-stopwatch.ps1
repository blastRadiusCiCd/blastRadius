param([Parameter(Mandatory=$true)][string]$Name)
$procs = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
  Where-Object { $_.CommandLine -like "*$Name.ps1*" })
foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force; "stopped $Name pid $($p.ProcessId)" }
if (-not $procs) { "no $Name process found" }
