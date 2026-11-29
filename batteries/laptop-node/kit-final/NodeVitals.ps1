# NodeVitals - continuous vitals logger + admission state.
# Runs as SYSTEM at boot. Writes vitals-log.csv (append) and
# vitals-state.json (current headroom verdict) every 60s.
$ErrorActionPreference = 'SilentlyContinue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
if (-not (Test-Path $kit)) { $kit = 'C:\laptop-kit' }
$csv = Join-Path $kit 'vitals-log.csv'
$state = Join-Path $kit 'vitals-state.json'
if (-not (Test-Path $csv)) { "ts,cpu_pct,ram_free_gb,ram_total_gb,disk_free_gb,thermal_c" | Out-File $csv }
while ($true) {
  $cpu = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 1).CounterSamples.CookedValue
  $os = Get-CimInstance Win32_OperatingSystem
  $ramFree = [math]::Round($os.FreePhysicalMemory/1MB, 2)
  $ramTot = [math]::Round($os.TotalVisibleMemorySize/1MB, 2)
  $disk = Get-PSDrive C
  $diskFree = [math]::Round($disk.Free/1GB, 1)
  $tz = Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue | Select-Object -First 1
  $thermal = if ($tz) { [math]::Round(($tz.CurrentTemperature/10) - 273.15, 1) } else { -1 }
  $ts = Get-Date -Format o
  "$ts,$([math]::Round($cpu,1)),$ramFree,$ramTot,$diskFree,$thermal" | Out-File $csv -Append
  # Admission predicate: headroom = CPU under 85 AND RAM free over 2GB
  # AND (no thermal reading OR thermal under 90C).
  $headroom = ($cpu -lt 85) -and ($ramFree -gt 2) -and (($thermal -lt 0) -or ($thermal -lt 90))
  @{ ts=$ts; headroom=$headroom; cpu_pct=[math]::Round($cpu,1); ram_free_gb=$ramFree; thermal_c=$thermal } | ConvertTo-Json | Out-File $state
  Start-Sleep -Seconds 60
}
