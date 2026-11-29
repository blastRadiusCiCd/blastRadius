$procs = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match 'Watch\.ps1' }
foreach ($p in $procs) { "PID $($p.ProcessId) :: $($p.CommandLine)" }
if (-not $procs) { "NO WATCH PROCESSES" }
